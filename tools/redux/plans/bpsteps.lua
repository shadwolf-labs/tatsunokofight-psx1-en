-- steps.lua (YM_STEPS presses/shots) plus an exec breakpoint YM_BP logging registers (YM_MAX hits)
local p = dofile((os.getenv("YM_PLAN"):gsub("bpsteps.lua$", "steps.lua")))
table.insert(p, 1, { frame = 2, bp = tonumber(os.getenv("YM_BP")), kind = "Exec", width = 4,
  max = tonumber(os.getenv("YM_MAX") or "50"), reg = os.getenv("YM_REG") })
return p
