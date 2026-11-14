

Local gts9uwifi v145 fixes a concrete startup dependency: GPU initialization no longer waits for a desktop frame or sleeps15s. A bounded60s readiness/worker-failure gate runs after Data/addon preparation and before launchd;only actual qualified GPU plus registered accelerator count as ready. Original plugin/monitor/addon/trust and client scope are byte-identical to144. Local deadline and actual final ARM64 gate checks passed;early hardware initialization/discovery remain pending. Backboardd-only integration is not full-system multi-process GPU qualification.
