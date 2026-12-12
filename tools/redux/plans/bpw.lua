-- YM_BP=addr YM_KIND=Write|Read|Exec YM_AT=frame YM_MAX=n YM_END=frame [YM_A0=n bytes at a0]
return {
  { frame = tonumber(os.getenv("YM_AT") or "2"), bp = tonumber(os.getenv("YM_BP")), kind = os.getenv("YM_KIND") or "Exec",
    width = tonumber(os.getenv("YM_W") or "4"), max = tonumber(os.getenv("YM_MAX") or "10"),
    a0bytes = os.getenv("YM_A0") and tonumber(os.getenv("YM_A0")) or nil, reg = os.getenv("YM_REG") },
  { frame = tonumber(os.getenv("YM_END") or "200"), quit = true },
}
