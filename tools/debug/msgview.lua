-- String viewer for Dengeki Gakuen RPG: Cross of Venus Special (NDS / TPGJ).
-- Renders arbitrary strings (by id + hex-encoded CP932/ASCII bytes) through the game's
-- real dialogue box (NSC_Message::changeMessage at 0x020a7098), logs "TEXT <id>" for
-- textcover.py, and saves one PNG per string.
--
-- MUST be run with --debugger on DeSmuME so L.on_exec never misses under JIT.
-- Usage:
--   python -X utf8 tools/skill.py emu.py rom/dengeki_sp.nds --out work/qa/msgview \
--     --script tools/debug/warp.lua --script tools/debug/msgview.lua \
--     --var "SCENE='ch01'" --var "STRINGS_TSV='work/qa/sample_strings.tsv'" \
--     --frames 2400 --debugger --sheet
--
-- Optional vars:
--   STRINGS_TSV  path to TSV: id<TAB>hex_bytes (raw Shift-JIS/ASCII bytes, no 0x prefix).
--                If omitted, renders 4 built-in self-test strings (JP, ASCII, color tag, 3-line).
--   FROM, TO     1-based inclusive slice into STRINGS_TSV (for parallel blocks).
--   HOLD_FRAMES  frames to wait after changeMessage before shooting (default 10).

local function u32(a) return memory.readdword(a) end
local function u16(a) return memory.readword(a) end
local function u8(a) return memory.readbyte(a) end
local function w32(a, v) memory.writedword(a, v) end
local function w16(a, v) memory.writeword(a, v) end
local function w8(a, v) memory.writebyte(a, v) end

local ADDR_GLOBAL_VAL = 0x02124e30
local ADDR_OBJ_TABLE  = 0x027e0280
local ADDR_ARR_TABLE  = 0x020e0050
local ADDR_STR_POOL   = 0x020dfbc4
local ADDR_STR_BUCK   = 0x020e22ec
local ADDR_STR_REF    = 0x020e32f0
local ADDR_STR_CAP    = 0x020e42f4

local PC_CHANGE_MSG   = 0x020a7098  -- NSC_Message::changeMessage: r6=NSC_Message*, r5=args* ([r5+4]=str_id, [r5+12]=speed)
local SCRATCH_CAP     = 1024

local function hptr(addr)
  local h = u32(addr)
  if h < 0x02000000 or h >= 0x02800000 then return 0 end
  local p = u32(h)
  if p < 0x02000000 or p >= 0x02800000 then return 0 end
  return p
end

local function read_str(val)
  local spool = hptr(ADDR_STR_POOL)
  if spool == 0 then return nil end
  local b = math.floor(val / 65536)
  local idx = val % 65536
  if b < 1 or b > 1024 then return nil end
  local bptr = hptr(ADDR_STR_BUCK + b * 4)
  if bptr == 0 then return nil end
  local off = u32(bptr + idx * 4)
  if off == 0 then return nil end
  local hdr = spool + 12 + off
  local blen = u16(hdr)
  local t = {}
  for i = 0, math.min(blen, 64) - 1 do
    local c = u8(hdr + 4 + i)
    if c == 0 then break end
    t[#t + 1] = string.char(c)
  end
  return table.concat(t)
end

local function from_hex(hex)
  local out = {}
  for pair in hex:gmatch("%x%x") do
    out[#out + 1] = string.char(tonumber(pair, 16))
  end
  return table.concat(out)
end

local function load_strings()
  local list = {}
  if STRINGS_TSV and STRINGS_TSV ~= "" then
    local f = assert(io.open(STRINGS_TSV, "r"))
    local idx = 0
    for line in f:lines() do
      line = line:gsub("\r$", "")
      if line ~= "" and line:sub(1, 1) ~= "#" then
        local id, hid, hex = line:match("^([^\t]+)\t(%x+)\t(%x+)$")
        if not id then
          id, hex = line:match("^([^\t]+)\t(%x+)$")
          hid = id
        end
        if id and hex then
          idx = idx + 1
          if (not FROM or idx >= FROM) and (not TO or idx <= TO) then
            list[#list + 1] = { id = id, hid = hid, bytes = from_hex(hex) }
          end
        end
      end
    end
    f:close()
  else
    -- Built-in self-test strings (CP932 JP, ASCII, <C7> color tag, 3-line <BR> wrap)
    list = {
      { id = "demo_0001", bytes = from_hex("3c5345303e8e8482cc96bc914f82cd81408f7493fa88e4834c83598369") },
      { id = "demo_0002", bytes = "<SE0>Hello from Special msgview!<BR>Line 2 ASCII half-width test.<BR>Line 3 fits cleanly in box." },
      { id = "demo_0003", bytes = "<SE0><C7>Yellow highlight<C2> and <C6>Red<C2><BR>String viewer verified!" },
      { id = "demo_0004", bytes = "<SE0>Testing multi-page loop.<BR>Every string id is logged as TEXT." },
    }
  end
  assert(#list > 0, "msgview.lua: no strings to show")
  return list
end

local items = load_strings()
local cur_idx = 1
local hold_frames = HOLD_FRAMES or 10

-- Dynamic GameData scene-stack field indices (Special sorts fields by string ID)
local gd_stack_idx = nil
local gd_sp_idx = nil

local function resolve_gd_stack_idx(gd)
  local n = u32(gd + 0x4c)
  local names = hptr(gd + 0x50)
  if n == 0 or n > 512 or names == 0 then return end
  for i = 0, n - 1 do
    local nm = read_str(u32(names + i * 4))
    if nm == "m_GD_SceneStack" then gd_stack_idx = i
    elseif nm == "m_GD_SceneStack_SP" then gd_sp_idx = i end
  end
end

-- Allocate one reusable 1024-byte scratch StringPool slot on demand
local scratch_id = nil
local scratch_off = nil

local function ensure_scratch()
  local spool = hptr(ADDR_STR_POOL)
  if spool == 0 then return nil end
  if scratch_id then
    local b = math.floor(scratch_id / 65536)
    local idx = scratch_id % 65536
    local bptr = hptr(ADDR_STR_BUCK + b * 4)
    if bptr ~= 0 and u32(bptr + idx * 4) == scratch_off then
      return scratch_id
    end
    scratch_id = nil
  end
  for b = 1, 1024 do
    local cap = u32(ADDR_STR_CAP + b * 4)
    if cap > 0 then
      local bptr = hptr(ADDR_STR_BUCK + b * 4)
      local refptr = hptr(ADDR_STR_REF + b * 4)
      if bptr ~= 0 and refptr ~= 0 then
        for i = 0, cap - 1 do
          if u32(bptr + i * 4) == 0 then
            local off = u32(spool + 4)
            local ch = u32(spool + 8 + off)
            if (ch % 2) == 0 then
              local next_off = math.floor(ch / 256)
              local need = SCRATCH_CAP + 16
              local new_free = off + need
              w32(spool + 8 + new_free, next_off * 256)
              w32(spool + 8 + off, new_free * 256 + 0x15)
              w32(spool + 4, new_free)
              w32(bptr + i * 4, off)
              w32(refptr + i * 4, 20)
              scratch_off = off
              scratch_id = b * 65536 + i
              return scratch_id
            end
          end
        end
      end
    end
  end
  return nil
end

local function write_scratch(bytes)
  local sid = ensure_scratch()
  if not sid then return nil end
  local spool = hptr(ADDR_STR_POOL)
  local hdr = spool + 12 + scratch_off
  local n = math.min(#bytes, SCRATCH_CAP - 1)
  local sum = 0
  for i = 1, n do
    local c = string.byte(bytes, i)
    sum = sum + c
    w8(hdr + 4 + i - 1, c)
  end
  w8(hdr + 4 + n, 0)
  w16(hdr, n)
  w16(hdr + 2, sum % 65536)
  return sid
end

local function current_sys_is_talk()
  local gv = hptr(ADDR_GLOBAL_VAL)
  if gv == 0 or u32(gv + 2 * 8) ~= 3 then return false end
  local gd = hptr(ADDR_OBJ_TABLE + u32(gv + 2 * 8 + 4) * 4)
  if gd == 0 then return false end
  if not gd_stack_idx or not gd_sp_idx then resolve_gd_stack_idx(gd) end
  if not gd_stack_idx or not gd_sp_idx then return false end
  local fields = hptr(gd + 0x54)
  if fields == 0 then return false end
  local sp = u32(fields + gd_sp_idx * 8 + 4)
  if sp < 1 or sp > 16 then return false end
  local sarr = hptr(ADDR_ARR_TABLE + u32(fields + gd_stack_idx * 8 + 4) * 4)
  if sarr == 0 then return false end
  local sid = u32(sarr + ((sp - 1) * 4) * 8 + 4)
  local sys = read_str(sid)
  return sys == "Talk" or sys == "Walk"
end

local state_saved = false
local pending_shot = nil
local shot_wait = 0
local idle_after_advance = 0
local advancing = false
local finished = false

L.on_exec(PC_CHANGE_MSG, function()
  if finished or cur_idx > #items then return end
  if not current_sys_is_talk() then return end
  local r6 = memory.getregister("arm9.r6") -- NSC_Message*
  local r5 = memory.getregister("arm9.r5") -- args* ([r5+4]=str_id, [r5+12]=speed)
  local mf = hptr(r6 + 0x54)
  if mf == 0 then return end
  -- Filter to main dialogue MsgWindow1: field 0=screen(4=top, 2=bottom), field 1=x, field 2=y
  local mscr = u32(mf + 0 * 8 + 4)
  local my   = u32(mf + 2 * 8 + 4)
  if mscr ~= 4 or my < 110 or my > 170 then return end
  -- Skip empty box-clear calls (MsgWindow1 calls changeMessage("", 0) right before real text)
  local orig_sid = u32(r5 + 4)
  local ob = math.floor(orig_sid / 65536)
  local oi = orig_sid % 65536
  local spool = hptr(ADDR_STR_POOL)
  if spool == 0 or ob < 1 or ob > 1024 then return end
  local obptr = hptr(ADDR_STR_BUCK + ob * 4)
  if obptr == 0 then return end
  local ooff = u32(obptr + oi * 4)
  if ooff == 0 or u16(spool + 12 + ooff) == 0 then return end
  local item = items[cur_idx]
  local sid = write_scratch(item.bytes)
  if not sid then return end
  w32(r5 + 4, sid)   -- swap string argument
  w32(r5 + 12, 0)    -- instant draw speed (no_wait = 1)
  L.log("TEXT " .. (item.hid or item.id))
  pending_shot = { idx = cur_idx, id = item.id }
  shot_wait = hold_frames
  advancing = false
  idle_after_advance = 0
  cur_idx = cur_idx + 1
end)

L.on_frame(function(n)
  if finished then return end
  if pending_shot then
    shot_wait = shot_wait - 1
    if shot_wait <= 0 then
      if not NO_SHOTS then
        local safe = pending_shot.id:gsub("[^%w_%-]", "_")
        L.shot(string.format("m%04d_%s.png", pending_shot.idx, safe))
      end
      local was_first = (pending_shot.idx == 1)
      pending_shot = nil
      if cur_idx > #items then
        finished = true
        L.log("MSGVIEW_DONE count=" .. #items .. " frame " .. n)
        L.stop()
      elseif was_first and not state_saved and L.save_state then
        -- Save right when box #1 is waiting for A -> pressing A draws box #2 in ~5 frames!
        L.save_state("msgview_loop.dst")
        state_saved = true
        L.log("MSGVIEW_LOOP_STATE frame " .. n)
        L.press("a", 3)
        L.press("-", 6)
        advancing = true
        idle_after_advance = 0
      elseif state_saved and FAST_LOOP and L.load_state then
        -- Rewind straight back to box #1 ready-for-A -> ~10 frames per string instead of 130!
        scratch_id = nil
        L.load_state("msgview_loop.dst")
        L.press("a", 3)
        L.press("-", 6)
        advancing = true
        idle_after_advance = 0
      else
        L.press("a", 4)
        L.press("-", 12)
        advancing = true
        idle_after_advance = 0
      end
    end
  elseif advancing then
    idle_after_advance = idle_after_advance + 1
    if idle_after_advance % 12 == 0 then
      L.press("a", 3)
      L.press("-", 6)
    end
    if idle_after_advance >= 60 and state_saved and L.load_state then
      L.log("MSGVIEW_REWIND at idx=" .. cur_idx .. " frame " .. n)
      scratch_id = nil
      advancing = false
      idle_after_advance = 0
      L.load_state("msgview_loop.dst")
      L.press("a", 3)
      L.press("-", 6)
      advancing = true
    end
  end
end)
