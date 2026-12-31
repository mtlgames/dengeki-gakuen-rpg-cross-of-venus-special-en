-- Debug warp for Dengeki Gakuen RPG: Cross of Venus Special (NDS / TPGJ).
-- Boots cold, waits for Main::main to initialize GameData (m_GD_SceneStack[0] == "Menu_Logo"),
-- then warps directly into any chapter, map, battle, boss rush, menu, shop, library, zukan,
-- minigame (1..4) or ending.
--
-- Usage:
--   python -X utf8 tools/skill.py emu.py rom/dengeki_sp.nds --out work/qa/warp \
--     --script tools/debug/warp.lua --var "SCENE='ch01'" --frames 900 --sheet
--
-- Options (--var NAME=1):
--   GOD=1   Keep party HP/EP topped up in GameData
--   NOENC=1 Disable random battles (m_GD_Debug_BattleSwitch = 0)
--   FAST=1  Fast message speed (m_GD_Message_Speed = 2) + max money/coins
--
-- SCENE_FLAG / SCENE_VAL (passed by scene_states.py regen):
--   0x0001 = active GameData.scene_GetCurrentSystem() 16-bit string hash == SCENE_VAL
--   0x0002 = active system is Talk or Walk AND GameData.m_GD_chapterID == SCENE_VAL
--   0x0003 = active system is Walk AND GameData.m_GD_mapID == SCENE_VAL
--   0x0004 = Battle.pack active (GetRandomBattle interned in ISCRIPT string table)
--   0x0005 = active system is Walk (used by --sav-cases to prove a loaded save reached the field)
--   0x0006 = active system is Menu_EnvSetting AND GameData.m_GD_BattleCustomKey == SCENE_VAL
--   0x0007 = live script class object with class-name 16-bit hash == SCENE_VAL
--   0x0008 = active system is Walk AND GameData.m_GD_areaID == SCENE_VAL
--   >= 0x02000000 = raw ARM9 RAM byte memory.readbyte(SCENE_FLAG) == SCENE_VAL

local function u32(a) return memory.readdword(a) end
local function u16(a) return memory.readword(a) end
local function u8(a) return memory.readbyte(a) end
local function w32(a, v) memory.writedword(a, v) end
local function w16(a, v) memory.writeword(a, v) end
local function w8(a, v) memory.writebyte(a, v) end

-- Fixed ARM9 static addresses for ISCRIPT VM tables (verified on TPGJ):
local ADDR_GLOBAL_VAL = 0x02124e30  -- Handle -> GlobalValue array (8-byte (type, val) slots)
local ADDR_OBJ_TABLE  = 0x027e0280  -- DTCM object handle table [obj_id * 4]
local ADDR_ARR_TABLE  = 0x020e0050  -- Array handle table [arr_id * 4]
local ADDR_ARR_LEN    = 0x020e0850  -- Array length table [arr_id * 4]
local ADDR_STR_POOL   = 0x020dfbc4  -- Handle -> StringPool
local ADDR_STR_BUCK   = 0x020e22ec  -- String hash bucket handle table [bucket * 4]
local ADDR_STR_REF    = 0x020e32f0  -- String hash bucket refcount handle table [bucket * 4]
local ADDR_STR_CAP    = 0x020e42f4  -- String hash bucket capacity table [bucket * 4]
local OBJ_VTABLE      = 0x020d1414  -- ScriptClass instance vtable pointer

-- GameData and GameData_CharaStatus fields are resolved dynamically by name (see map_obj_fields)

local function hptr(addr)
  local h = u32(addr)
  if h < 0x02000000 or h >= 0x02800000 then return 0 end
  local p = u32(h)
  if p < 0x02000000 or p >= 0x02800000 then return 0 end
  return p
end

local function str_hash(s)
  local sum = 0
  for i = 1, #s do sum = sum + string.byte(s, i) end
  return sum % 65536
end

local function read_str(val)
  local spool = hptr(ADDR_STR_POOL)
  if spool == 0 then return nil, 0 end
  local b = math.floor(val / 65536)
  local idx = val % 65536
  if b < 1 or b > 1024 then return nil, 0 end
  local bptr = hptr(ADDR_STR_BUCK + b * 4)
  if bptr == 0 then return nil, 0 end
  local off = u32(bptr + idx * 4)
  if off == 0 then return nil, 0 end
  local hdr = spool + 12 + off
  local blen = u16(hdr)
  local h16 = u16(hdr + 2)
  local t = {}
  for i = 0, math.min(blen, 64) - 1 do
    local c = u8(hdr + 4 + i)
    if c == 0 then break end
    t[#t + 1] = string.char(c)
  end
  return table.concat(t), h16
end

local function find_str_id(s)
  local spool = hptr(ADDR_STR_POOL)
  if spool == 0 then return nil end
  local sum = str_hash(s)
  local b = (sum % 1024) + 1
  local cap = u32(ADDR_STR_CAP + b * 4)
  if cap == 0 then return nil end
  local bptr = hptr(ADDR_STR_BUCK + b * 4)
  if bptr == 0 then return nil end
  for i = 0, cap - 1 do
    local off = u32(bptr + i * 4)
    if off ~= 0 then
      local hdr = spool + 12 + off
      if u16(hdr) == #s then
        local eq = true
        for k = 1, #s do
          if u8(hdr + 4 + k - 1) ~= string.byte(s, k) then eq = false; break end
        end
        if eq then return b * 65536 + i end
      end
    end
  end
  return nil
end

local function intern_str(s)
  local spool = hptr(ADDR_STR_POOL)
  if spool == 0 then return nil, "no spool" end
  local sum = str_hash(s)
  local b = (sum % 1024) + 1
  local cap = u32(ADDR_STR_CAP + b * 4)
  if cap == 0 then return nil, "empty bucket " .. b end
  local bptr = hptr(ADDR_STR_BUCK + b * 4)
  local refptr = hptr(ADDR_STR_REF + b * 4)
  if bptr == 0 or refptr == 0 then return nil, "null bucket ptr" end
  local free_idx = nil
  for i = 0, cap - 1 do
    local off = u32(bptr + i * 4)
    if off == 0 then
      if not free_idx then free_idx = i end
    else
      local hdr = spool + 12 + off
      if u16(hdr) == #s then
        local eq = true
        for k = 1, #s do
          if u8(hdr + 4 + k - 1) ~= string.byte(s, k) then eq = false; break end
        end
        if eq then return b * 65536 + i, "existing" end
      end
    end
  end
  if not free_idx then return nil, "bucket full" end
  local off = u32(spool + 4)
  local ch = u32(spool + 8 + off)
  if (ch % 2) ~= 0 then return nil, string.format("spool busy 0x%x", off) end
  local next_off = math.floor(ch / 256)
  local need = math.floor((#s + 1 + 4 + 4 + 3) / 4) * 4
  local new_free = off + need
  w32(spool + 8 + new_free, next_off * 256)
  w32(spool + 8 + off, new_free * 256 + 0x15)
  w32(spool + 4, new_free)
  local hdr = spool + 12 + off
  w16(hdr, #s)
  w16(hdr + 2, sum)
  for k = 1, #s do w8(hdr + 4 + k - 1, string.byte(s, k)) end
  w8(hdr + 4 + #s, 0)
  w32(bptr + free_idx * 4, off)
  w32(refptr + free_idx * 4, 10)
  return b * 65536 + free_idx, "interned"
end

-- Dynamic field-name -> index cache (Special's ISCRIPT sorts object fields by string ID for binary search)
local GD_IDX = nil
local CS_IDX = nil

local function map_obj_fields(obj)
  local n = u32(obj + 0x4c)
  local names = hptr(obj + 0x50)
  if n == 0 or n > 512 or names == 0 then return nil end
  local map = {}
  for i = 0, n - 1 do
    local nm = read_str(u32(names + i * 4))
    if nm then map[nm] = i end
  end
  return map
end

local function get_gd_fields()
  local gv = hptr(ADDR_GLOBAL_VAL)
  if gv == 0 then return 0 end
  if u32(gv + 2 * 8) ~= 3 then return 0 end
  local gd_id = u32(gv + 2 * 8 + 4)
  local gd = hptr(ADDR_OBJ_TABLE + gd_id * 4)
  if gd == 0 then return 0 end
  local fields = hptr(gd + 0x54)
  if fields ~= 0 and not GD_IDX then
    GD_IDX = map_obj_fields(gd)
  end
  return fields
end

local function gd_int(fields, name)
  local idx = GD_IDX and GD_IDX[name]
  if not idx then return 0 end
  return u32(fields + idx * 8 + 4)
end

local function set_gd_int(fields, name, val)
  local idx = GD_IDX and GD_IDX[name]
  if not idx then return end
  w32(fields + idx * 8, 0)
  w32(fields + idx * 8 + 4, val)
end

local function fill_gd_arr(fields, name, val)
  local idx = GD_IDX and GD_IDX[name]
  if not idx then return end
  if u32(fields + idx * 8) ~= 2 then return end
  local aid = u32(fields + idx * 8 + 4)
  local aptr = hptr(ADDR_ARR_TABLE + aid * 4)
  local alen = u32(ADDR_ARR_LEN + aid * 4)
  if aptr == 0 or alen == 0 or alen > 256 then return end
  for i = 0, alen - 1 do
    w32(aptr + i * 8, 0)
    w32(aptr + i * 8 + 4, val)
  end
end

local function set_gd_flag_bit(fields, bit)
  local idx = GD_IDX and GD_IDX["m_GD_flags"]
  if not idx or u32(fields + idx * 8) ~= 2 then return end
  local aid = u32(fields + idx * 8 + 4)
  local aptr = hptr(ADDR_ARR_TABLE + aid * 4)
  local alen = u32(ADDR_ARR_LEN + aid * 4)
  local wi = math.floor(bit / 32)
  if aptr == 0 or wi >= alen then return end
  local cur = u32(aptr + wi * 8 + 4)
  local mask = 2 ^ (bit % 32)
  if math.floor(cur / mask) % 2 == 0 then
    w32(aptr + wi * 8 + 4, cur + mask)
  end
end

-- Instant RAM unlock of all Zukan, Scene Replay, Bookshelf, Items, Money, Coins
local function unlock_all(fields)
  fill_gd_arr(fields, "m_aryItemFlag", 5)
  fill_gd_arr(fields, "m_aryKityouFlag", 0xFFFFFFFF)
  fill_gd_arr(fields, "m_aryCardZukanFlag", 0xFFFFFFFF)
  fill_gd_arr(fields, "m_aryCharZukanFlag", 0xFFFFFFFF)
  fill_gd_arr(fields, "m_aryEventZukanFlag", 0xFFFFFFFF)
  fill_gd_arr(fields, "m_GD_GetSceneFlag", 0xFFFFFFFF)
  set_gd_int(fields, "m_aryBookZukanFlag", 0xFFFFFFFF)
  set_gd_int(fields, "m_GD_ClearChapter", 16)
  set_gd_int(fields, "m_GD_ClearGame", 1)
  set_gd_int(fields, "m_GD_SpecialBookFlag", 3)
  set_gd_int(fields, "m_GD_Party_Money", 50000)
  set_gd_int(fields, "m_GD_Party_Gold", 5000)
  set_gd_int(fields, "m_GD_Party_Member", 0x7FF)
  for _, bit in ipairs({496, 1803, 1806, 1812, 1814,
                        2045, 2046, 2047, 2102, 2103, 2104, 2105, 2106,
                        2117, 2118, 2119, 2120, 2121, 2122, 2123, 2124,
                        2169, 2170, 2171, 2172, 2173, 2174, 2175, 2176,
                        2177, 2178, 2179, 2180, 2181, 2182, 2183, 2184, 2185, 2186}) do
    set_gd_flag_bit(fields, bit)
  end
end

local function set_gd_str(fields, name, str)
  local idx = GD_IDX and GD_IDX[name]
  if not idx then return false end
  local sid = intern_str(str)
  if not sid then return false end
  w32(fields + idx * 8, 1)
  w32(fields + idx * 8 + 4, sid)
  return true
end

local function set_pl_pos(fields, x, z, v)
  set_gd_int(fields, "m_GD_positionX", x)
  set_gd_int(fields, "m_GD_positionZ", z)
  set_gd_int(fields, "m_GD_positionV", v or 0)
  set_gd_int(fields, "m_GD_mapID_old", 0xFFFFFFFF)
  set_gd_int(fields, "m_GD_areaID_old", 0xFFFFFFFF)
end

local function setup_boss_rush(fields)
  unlock_all(fields)
  set_gd_int(fields, "m_GD_chapterID", 0)
  set_gd_int(fields, "m_GD_mapID", 0)
  set_gd_int(fields, "m_GD_areaID", 5)
  set_gd_str(fields, "m_GD_ReserveEvent", "KAIWA_EDITOR01")
end

local function setup_travel(fields)
  set_gd_int(fields, "m_GD_chapterID", 0)
  set_gd_int(fields, "m_GD_mapID", 0)
  set_gd_int(fields, "m_GD_areaID", 4)
  for _, bit in ipairs({2044, 2047, 490}) do set_gd_flag_bit(fields, bit) end
end

local function get_scene_info(fields)
  local sp = gd_int(fields, "m_GD_SceneStack_SP")
  if sp < 1 or sp > 16 then return nil, 0, nil end
  local stack_id = gd_int(fields, "m_GD_SceneStack")
  local sarr = hptr(ADDR_ARR_TABLE + stack_id * 4)
  if sarr == 0 then return nil, 0, nil end
  local top = (sp - 1) * 4
  local s_sys, h_sys = read_str(u32(sarr + (top + 0) * 8 + 4))
  local s_ev = read_str(u32(sarr + (top + 1) * 8 + 4))
  return s_sys, h_sys, s_ev, sarr, top
end

local function set_scene_stack(fields, sys_name, ev_name, ev_int)
  local stack_id = gd_int(fields, "m_GD_SceneStack")
  local sarr = hptr(ADDR_ARR_TABLE + stack_id * 4)
  if sarr == 0 then return false, "no stack" end
  local sid, h1 = intern_str(sys_name)
  if not sid then return false, "sys " .. tostring(h1) end
  w32(sarr + 0, 1); w32(sarr + 4, sid)
  if ev_int ~= nil then
    w32(sarr + 8, 0); w32(sarr + 12, ev_int)
  else
    local eid, h2 = intern_str(ev_name or sys_name)
    if not eid then return false, "ev " .. tostring(h2) end
    w32(sarr + 8, 1); w32(sarr + 12, eid)
  end
  set_gd_int(fields, "m_GD_SceneStack_SP", 1)
  return true
end

local function has_live_obj_hash(want_h16)
  for id = 1, 511 do
    local obj = hptr(ADDR_OBJ_TABLE + id * 4)
    if obj ~= 0 and u32(obj) == OBJ_VTABLE then
      local cid = u32(obj + 0x0c)
      local _, h16 = read_str(cid)
      if h16 == want_h16 then return true end
    end
  end
  return false
end

local function tap(key, times, gap)
  times = times or 1
  gap = gap or 10
  for _ = 1, times do
    L.press(key, 4)
    L.press("-", gap)
  end
end

local function wait(frames)
  L.press("-", frames)
end

-- Navigate DebugMenu (starts at page 0, row 0) once Main_Debug.pack is loaded
local function queue_debug_pick(page, row)
  wait(140)
  if page > 0 then tap("right", page, 10) end
  if row > 0 then tap("down", row, 10) end
  tap("a", 1, 30)
end

local function queue_chapter(page, row)
  queue_debug_pick(0, 3) -- ChapterSelectStart
  wait(40)
  if page <= 8 then
    if page > 0 then tap("right", page, 10) end
  else
    tap("left", 17 - page, 10)
  end
  if row > 0 then tap("down", row, 10) end
  tap("a", 1, 30)
end

local function queue_map(page, row)
  queue_debug_pick(0, 2) -- MAPSelectStart
  wait(40)
  if page > 0 then tap("right", page, 10) end
  if row > 0 then tap("down", row, 10) end
  tap("a", 1, 30)
end

-- Scene table
local SCENES = {
  -- === Title, boot, config, save/load, flow screens ===
  title          = { boot = "Menu_Title" },
  title_menu     = { boot = "Menu_Title", queue = function() wait(90); tap("a", 1, 40) end },
  name_entry     = { boot = "Menu_Title", queue = function() wait(90); tap("a", 1, 70); tap("a", 1, 40) end },
  load_screen    = { boot = "Menu_Title", queue = function() wait(90); tap("a", 1, 70); tap("down", 1, 16); tap("a", 1, 40) end },
  env_config     = { boot = "Menu_Title", queue = function() wait(90); tap("a", 1, 70); tap("down", 2, 16); tap("a", 1, 40) end },
  key_config     = { boot = "Menu_Title", queue = function() wait(90); tap("a", 1, 70); tap("down", 2, 16); tap("a", 1, 70); tap("down", 5, 14); tap("right", 1, 16); tap("a", 1, 40) end },
  gameover       = { boot = "Menu_GameOver" },
  to_be_continue = { boot = "Menu_ToBeContinue" },
  levelup        = { boot = "Menu_Levelup", setup = function(f) set_gd_int(f, "m_GD_Party_PowerPoint", 10) end },
  ending         = { boot = "DebugMenu", queue = function() queue_debug_pick(1, 0) end },
  debug_menu     = { boot = "DebugMenu" },

  -- === Pause menu & every submenu (from school map with full unlocks) ===
  pause_menu     = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_map(0, 0); wait(160); tap("x", 1, 40) end },
  menu_item      = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_map(0, 0); wait(160); tap("x", 1, 60); tap("a", 1, 40) end },
  menu_formation = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_map(0, 0); wait(160); tap("x", 1, 60); tap("down", 1, 16); tap("a", 1, 40) end },
  menu_waza      = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_map(0, 0); wait(160); tap("x", 1, 60); tap("down", 2, 16); tap("a", 1, 45); tap("a", 1, 40) end },
  menu_status    = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_map(0, 0); wait(160); tap("x", 1, 60); tap("down", 3, 16); tap("a", 1, 45); tap("a", 1, 40) end },
  menu_option    = { boot = "Menu_Option", setup = unlock_all },
  save_screen    = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_map(0, 0); wait(160); tap("x", 1, 60); tap("right", 1, 16); tap("down", 1, 16); tap("a", 1, 40) end },
  card_menu      = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_map(0, 0); wait(160); tap("x", 1, 60); tap("right", 1, 16); tap("a", 1, 40) end },

  -- === School hub: Library, Bookshelf, Tutorials, Shops, Casino, Minigames (1..4), Boss Rush ===
  library        = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(1, 2) end },
  bookshelf      = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(1, 2); wait(120); tap("down", 1, 16); tap("a", 1, 40) end },
  tutorials      = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(1, 2); wait(120); tap("a", 1, 60); tap("down", 1, 16); tap("a", 1, 90); tap("a", 1, 40) end },
  tutorials_dir  = { boot = "Gakuen_Tutorial", setup = unlock_all },
  shop_item      = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(3, 0) end },
  shop_card      = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(3, 1) end },
  casino         = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(2, 4) end },
  minigame_1     = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(2, 0) end },
  minigame_2     = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(2, 1) end },
  minigame_3     = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(2, 2) end },
  minigame_4     = { boot = "MiniGame_004", setup = unlock_all },
  boss_rush      = { boot = "Walk", setup = setup_boss_rush, queue = function() wait(220); tap("a", 2, 45) end },
  travel         = { boot = "Walk", setup = setup_travel, queue = function() wait(230); tap("a", 2, 60) end },
  movie_viewer   = { boot = "DebugMenu", queue = function() queue_debug_pick(1, 1) end },

  -- === All 4 Zukan screens (unlocked + opening an entry; zukan_char also shows Scene Replay) ===
  zukan_book     = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(1, 2); wait(120); tap("down", 2, 16); tap("a", 1, 60); tap("a", 1, 100); tap("a", 1, 60); tap("a", 1, 50); tap("a", 1, 40) end },
  zukan_char     = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(1, 2); wait(120); tap("down", 2, 16); tap("a", 1, 60); tap("down", 1, 16); tap("a", 1, 100); tap("down", 1, 16); tap("a", 1, 40) end },
  zukan_card     = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(1, 2); wait(120); tap("down", 2, 16); tap("a", 1, 60); tap("down", 2, 16); tap("a", 1, 100); tap("a", 1, 40) end },
  zukan_event    = { boot = "DebugMenu", setup = unlock_all, queue = function() queue_debug_pick(1, 2); wait(120); tap("down", 2, 16); tap("a", 1, 60); tap("down", 3, 16); tap("a", 1, 100); tap("a", 1, 40) end },

  -- === Battles ===
  battle_select  = { boot = "DebugMenu", queue = function() queue_debug_pick(0, 4) end },
  battle_normal  = { boot = "DebugMenu", queue = function() queue_debug_pick(0, 4); wait(45); tap("start", 1, 40) end },
  battle_boss    = { boot = "DebugMenu", queue = function() queue_debug_pick(0, 4); wait(45); tap("down", 2, 10); tap("right", 3, 10); tap("start", 1, 40) end },

  -- === Maps (3D field) ===
  map_school     = { boot = "DebugMenu", queue = function() queue_map(0, 0) end },
  map_ch01       = { boot = "DebugMenu", queue = function() queue_map(1, 0) end },
  map_ch01_gate    = { boot = "Walk", setup = function(f) unlock_all(f); set_gd_int(f, "m_GD_chapterID", 1); set_gd_int(f, "m_GD_mapID", 1); set_gd_int(f, "m_GD_areaID", 0); set_pl_pos(f, 700, 460, 0) end },
  map_ch05_plates  = { boot = "Walk", setup = function(f) unlock_all(f); set_gd_int(f, "m_GD_chapterID", 5); set_gd_int(f, "m_GD_mapID", 5); set_gd_int(f, "m_GD_areaID", 7); set_pl_pos(f, 1160, 440, 0) end },
  map_ch06_floor   = { boot = "Walk", setup = function(f) unlock_all(f); set_gd_int(f, "m_GD_chapterID", 6); set_gd_int(f, "m_GD_mapID", 6); set_gd_int(f, "m_GD_areaID", 1); set_pl_pos(f, 860, 740, 0) end },
  map_ch07_pw      = { boot = "Walk", setup = function(f) unlock_all(f); set_gd_int(f, "m_GD_chapterID", 7); set_gd_int(f, "m_GD_mapID", 7); set_gd_int(f, "m_GD_areaID", 1); set_gd_flag_bit(f, 700); set_gd_flag_bit(f, 750); set_gd_flag_bit(f, 753); set_gd_str(f, "m_GD_ReserveEvent", "PASSWORD") end },
  map_ch09_fest    = { boot = "Walk", setup = function(f) unlock_all(f); set_gd_int(f, "m_GD_chapterID", 9); set_gd_int(f, "m_GD_mapID", 9); set_gd_int(f, "m_GD_areaID", 10); set_pl_pos(f, 550, 1100, 0) end },
  map_ch09_posters = { boot = "Walk", setup = function(f) unlock_all(f); set_gd_int(f, "m_GD_chapterID", 9); set_gd_int(f, "m_GD_mapID", 9); set_gd_int(f, "m_GD_areaID", 40); set_pl_pos(f, 1570, 1200, 0) end },
  map_ch14_comiket = { boot = "Walk", setup = function(f) unlock_all(f); set_gd_int(f, "m_GD_chapterID", 14); set_gd_int(f, "m_GD_mapID", 14); set_gd_int(f, "m_GD_areaID", 3); set_pl_pos(f, 700, 700, 0) end },
  errand_horo      = { boot = "Walk", setup = function(f) set_gd_int(f, "m_GD_chapterID", 0); set_gd_int(f, "m_GD_mapID", 0); set_gd_int(f, "m_GD_areaID", 2); set_gd_int(f, "m_GD_ClearChapter", 6); set_gd_flag_bit(f, 2046); set_gd_str(f, "m_GD_ReserveEvent", "KAIWA_HORO") end },
  errand_firo      = { boot = "Walk", setup = function(f) set_gd_int(f, "m_GD_chapterID", 0); set_gd_int(f, "m_GD_mapID", 0); set_gd_int(f, "m_GD_areaID", 8); set_gd_int(f, "m_GD_ClearChapter", 10); set_gd_str(f, "m_GD_ReserveEvent", "KAIWA_FIRO") end },
  errand_misaka    = { boot = "Walk", setup = function(f) set_gd_int(f, "m_GD_chapterID", 0); set_gd_int(f, "m_GD_mapID", 0); set_gd_int(f, "m_GD_areaID", 4); set_gd_int(f, "m_GD_ClearChapter", 10); set_gd_str(f, "m_GD_ReserveEvent", "KAIWA_MISAKA") end },

  -- === All 16 Main Chapters + 3 S-Chapters ===
  ch01           = { boot = "DebugMenu", queue = function() queue_chapter(0, 0) end },
  ch02           = { boot = "DebugMenu", queue = function() queue_chapter(1, 0) end },
  ch03           = { boot = "DebugMenu", queue = function() queue_chapter(2, 0) end },
  ch04           = { boot = "DebugMenu", queue = function() queue_chapter(3, 0) end },
  ch05           = { boot = "DebugMenu", queue = function() queue_chapter(4, 0) end },
  ch06           = { boot = "DebugMenu", queue = function() queue_chapter(5, 0) end },
  ch07           = { boot = "DebugMenu", queue = function() queue_chapter(6, 0) end },
  ch08           = { boot = "DebugMenu", queue = function() queue_chapter(7, 0) end },
  ch09           = { boot = "DebugMenu", queue = function() queue_chapter(8, 0) end },
  ch10           = { boot = "DebugMenu", queue = function() queue_chapter(9, 0) end },
  ch11           = { boot = "DebugMenu", queue = function() queue_chapter(10, 0) end },
  ch12           = { boot = "DebugMenu", queue = function() queue_chapter(11, 0) end },
  ch13           = { boot = "DebugMenu", queue = function() queue_chapter(12, 0) end },
  ch14           = { boot = "DebugMenu", queue = function() queue_chapter(13, 0) end },
  ch15           = { boot = "DebugMenu", queue = function() queue_chapter(14, 0) end },
  ch16           = { boot = "DebugMenu", queue = function() queue_chapter(15, 0) end },
  ch_s1_spice    = { boot = "DebugMenu", queue = function() queue_chapter(16, 0) end },
  ch_s2_baccano  = { boot = "DebugMenu", queue = function() queue_chapter(16, 1) end },
  ch_s3_inukami  = { boot = "DebugMenu", queue = function() queue_chapter(16, 2) end },
}

-- Opt-in cheats
local function cheats(fields)
  if fields == 0 then return end
  if NOENC then set_gd_int(fields, "m_GD_Debug_BattleSwitch", 0) end
  if FAST then
    set_gd_int(fields, "m_GD_Message_Speed", 2)
    set_gd_int(fields, "m_GD_Party_Money", 999999)
    set_gd_int(fields, "m_GD_Party_Gold", 99999)
  end
  if GOD then
    local st_id = gd_int(fields, "m_GD_Party_Status")
    local st_arr = hptr(ADDR_ARR_TABLE + st_id * 4)
    local st_len = u32(ADDR_ARR_LEN + st_id * 4)
    if st_arr ~= 0 and st_len > 0 and st_len <= 16 then
      for i = 0, st_len - 1 do
        if u32(st_arr + i * 8) == 3 then
          local ch_obj = hptr(ADDR_OBJ_TABLE + u32(st_arr + i * 8 + 4) * 4)
          if ch_obj ~= 0 then
            if not CS_IDX then CS_IDX = map_obj_fields(ch_obj) end
            local cf = hptr(ch_obj + 0x54)
            if cf ~= 0 and CS_IDX and CS_IDX.m_HP and CS_IDX.m_maxHP then
              local mhp = u32(cf + CS_IDX.m_maxHP * 8 + 4)
              local mep = u32(cf + CS_IDX.m_maxEP * 8 + 4)
              if mhp > 0 and mhp < 100000 then w32(cf + CS_IDX.m_HP * 8 + 4, mhp) end
              if mep > 0 and mep < 100000 then w32(cf + CS_IDX.m_EP * 8 + 4, mep) end
            end
          end
        end
      end
    end
  end
end

local function check_flag(fields)
  if not SCENE_FLAG then return false end
  if SCENE_FLAG >= 0x02000000 then
    return u8(SCENE_FLAG) == SCENE_VAL
  end
  if SCENE_FLAG == 0x0004 then
    return find_str_id("GetRandomBattle") ~= nil
  elseif SCENE_FLAG == 0x0007 then
    return has_live_obj_hash(SCENE_VAL)
  end
  if fields == 0 then return false end
  local sys, h16 = get_scene_info(fields)
  if not sys then return false end
  if SCENE_FLAG == 0x0001 then
    return h16 == SCENE_VAL
  elseif SCENE_FLAG == 0x0002 then
    return (sys == "Talk" or sys == "Walk") and gd_int(fields, "m_GD_chapterID") == SCENE_VAL
  elseif SCENE_FLAG == 0x0003 then
    return sys == "Walk" and gd_int(fields, "m_GD_mapID") == SCENE_VAL
  elseif SCENE_FLAG == 0x0005 then
    return sys == "Walk"
  elseif SCENE_FLAG == 0x0006 then
    return sys == "Menu_EnvSetting" and gd_int(fields, "m_GD_BattleCustomKey") == SCENE_VAL
  elseif SCENE_FLAG == 0x0008 then
    return sys == "Walk" and gd_int(fields, "m_GD_areaID") == SCENE_VAL
  end
  return false
end

local warped = SCENE == nil or SCENE == ""
local queued = warped
if not warped and not SCENES[SCENE] then error("warp.lua: no scene " .. tostring(SCENE)) end
local last = nil
local travel_queued = false

L.on_frame(function(n)
  local fields = get_gd_fields()
  cheats(fields)
  if CARDS and n == 200 then
    -- Ten-byte CardStatus records. A purchase of card 201 writes c9 00
    -- 00 00 01 04 00 00 00 00 to the first record in Special.
    local ids = GROW and {1, 301, 302, 303, 304, 305, 306, 307, 308} or {201, 301, 1, 2, 3, 4, 5}
    for i, id in ipairs(ids) do
      local p = 0x020ed79c + (i-1)*10
      w16(p, id)
      w16(p+4, 0x401)
    end
  end
  if SCENE == "travel" and warped and not travel_queued and find_str_id("KAIWA_YOUKO") then
    assert(set_gd_str(fields, "m_GD_ReserveEvent", "KAIWA_YOUKO"))
    L.log("YOUKO event queued " .. n)
    travel_queued = true
  end
  if not warped and fields ~= 0 then
    local sys = get_scene_info(fields)
    if sys == "Menu_Logo" then
      local sc = SCENES[SCENE]
      if sc.setup then sc.setup(fields) end
      if PARTY then
        set_gd_int(fields, "m_GD_Party_Member", 0x7ff)
      end
      if PLAYER then
        local aid = gd_int(fields, "m_GD_PlayerNameCode")
        local aptr = hptr(ADDR_ARR_TABLE + aid * 4)
        local alen = u32(ADDR_ARR_LEN + aid * 4)
        if aptr == 0 or alen < #PLAYER then error("warp.lua: no name array (len=" .. tostring(alen) .. ")") end
        for i, code in ipairs(PLAYER) do
          w32(aptr + (i - 1) * 8, 0)
          w32(aptr + (i - 1) * 8 + 4, code)
        end
      end
      local ok, err = set_scene_stack(fields, sc.boot, sc.ev or sc.boot, sc.ev_int)
      if not ok then error("warp.lua: set_scene_stack(" .. sc.boot .. ") failed: " .. tostring(err)) end
      if not sc.queue then queued = true end
      warped = true
      L.log("WARP " .. SCENE .. " -> " .. sc.boot .. " frame " .. n)
    end
  end
  if warped and not queued then
    local sc = SCENES[SCENE]
    local ready = true
    if sc.boot == "DebugMenu" then
      ready = find_str_id("ChapterSelectStart") ~= nil
    elseif sc.boot == "Menu_Title" then
      ready = find_str_id("Menu_EnvSetting") ~= nil
    end
    if ready then
      sc.queue()
      queued = true
      L.log("QUEUE " .. SCENE .. " frame " .. n)
    end
  end
  -- Optional extensions follow the scene's normal input queue.
  if warped and queued and EXTRA then
    for count, key in EXTRA:gmatch("(%d+)%s+([%w%-]+)") do
      L.press(key, tonumber(count))
    end
    EXTRA = nil
  end
  if SCENE_FLAG then
    local ok = warped and check_flag(fields)
    if ok ~= last then
      local sys = fields ~= 0 and (get_scene_info(fields) or "-") or "-"
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n .. " sys=" .. sys)
      last = ok
    end
  end
end)

-- Force a drop at the start of the three-slot results loop (--debugger).
if DROP then
  L.on_exec(0x02071f8c, function()
    local battle = u32(0x020ec9e0)
    if battle >= 0x02000000 and battle < 0x023fff00 then
      w16(battle + 0x3c, DROP)
      L.log("DROP " .. DROP)
    end
  end)
end
