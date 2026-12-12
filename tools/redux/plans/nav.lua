-- Generic navigation: YM_KEYS = "BUTTON@frame,BUTTON@frame,..." (frames after start); shots every YM_EVERY frames
-- until YM_END; optional YM_STATE=name@frame saves a state.
local p = {}
for k in string.gmatch(os.getenv("YM_KEYS") or "", "[^,]+") do
    local b, f = k:match("(%w+)@(%d+)")
    p[#p + 1] = { frame = tonumber(f), press = b, hold = 6 }
end
local every, last = tonumber(os.getenv("YM_EVERY") or "60"), tonumber(os.getenv("YM_END") or "1200")
for f = every, last, every do p[#p + 1] = { frame = f, shot = string.format("s%05d", f) } end
local st = os.getenv("YM_STATE")
if st then
    local n, f = st:match("(%w+)@(%d+)")
    p[#p + 1] = { frame = tonumber(f), state = n }
end
p[#p + 1] = { frame = last + 1, quit = true }
return p
