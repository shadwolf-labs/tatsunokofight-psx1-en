-- Boot and take a screenshot every 5 s for YM_SECS seconds (default 150).
local secs = tonumber(os.getenv("YM_SECS") or "150")
local p = {}
for s = 5, secs, 5 do p[#p + 1] = { frame = s * 60, shot = string.format("b%03d", s) } end
p[#p + 1] = { frame = secs * 60 + 1, quit = true }
return p
