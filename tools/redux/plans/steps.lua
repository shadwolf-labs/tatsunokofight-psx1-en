-- YM_STEPS = "KIND:ARG@frame,..." KIND = press BUTTON | shot NAME | dump NAME | state NAME; YM_END = last frame
local p = {}
for k in string.gmatch(os.getenv("YM_STEPS") or "", "[^,]+") do
    local kind, arg, f = k:match("(%w+):([%w_]+)@(%d+)")
    local s = { frame = tonumber(f) }
    if kind == "press" then s.press = arg; s.hold = 6 else s[kind] = arg end
    p[#p + 1] = s
end
-- YM_MEMLOAD = "FILE@HEXADDR" copies FILE into memory at frame 1 (test only: new program data into an old state)
-- several: "F1@A1;F2@A2"
local ml = os.getenv("YM_MEMLOAD")
if ml then
    for item in string.gmatch(ml, "[^;]+") do
        local f, a = item:match("(.+)@(%x+)")
        p[#p + 1] = { frame = 1, load = f, addr = tonumber(a, 16) }
    end
end
-- YM_POKES = "HEXADDR=HEXWORD;..." writes 32-bit words at frame 1 (test only: hook instructions into an old state)
local pk = os.getenv("YM_POKES")
if pk then
    for a, v in string.gmatch(pk, "(%x+)=(%x+)") do
        p[#p + 1] = { frame = 1, poke = tonumber(a, 16), value = tonumber(v, 16), size = 4 }
    end
end
local every = tonumber(os.getenv("YM_EVERY") or "0")
local last = tonumber(os.getenv("YM_END") or "600")
if every > 0 then for f = every, last, every do p[#p + 1] = { frame = f, shot = string.format("s%05d", f) } end end
p[#p + 1] = { frame = last + 1, quit = true }
return p
