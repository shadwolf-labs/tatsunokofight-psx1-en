local steps = {}
for k in string.gmatch(os.getenv("YM_KEYS") or "", "[^,]+") do
  local b, f = k:match("(%w+)@(%d+)"); steps[#steps+1] = { frame = tonumber(f), press = b }
end
steps[#steps+1] = { frame = tonumber(os.getenv("YM_AT") or "2"), bp = tonumber(os.getenv("YM_BP")), kind = os.getenv("YM_KIND") or "Exec",
    width = tonumber(os.getenv("YM_W") or "4"), max = tonumber(os.getenv("YM_MAX") or "10"),
    a0bytes = os.getenv("YM_A0") and tonumber(os.getenv("YM_A0")) or nil, reg = os.getenv("YM_REG") }
steps[#steps+1] = { frame = tonumber(os.getenv("YM_END") or "200"), quit = true }
return steps
