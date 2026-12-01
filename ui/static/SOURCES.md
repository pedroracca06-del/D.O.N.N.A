# Vendored static assets (served by NOVA itself, no third-party requests at runtime)
Approved by Pedro 2026-11-30 ("break that ... approved") as an exception to the old
"no external font/library" rule: NOVA ships its own copies.

| File | Source | Version | SHA-256 |
|---|---|---|---|
| vendor/three.module.min.js | npm `three` (build/) | 0.171.0 | 7beca683cc871059d68974082de4a98e3e589ae0c4322f1a22a25954d97552f1 |
| vendor/three.core.min.js | npm `three` (build/) | 0.171.0 | b54705636e2190fa8b8ccaa7212407340b5b4248a86fda2709a5a15798880b3e |
| fonts/InterVariable.woff2 | github.com/rsms/inter release | v4.1 | 693b77d4f32ee9b8bfc995589b5fad5e99adf2832738661f5402f9978429a8e3 |
| fonts/JetBrainsMono-Light.woff2 | github.com/JetBrains/JetBrainsMono release | 2.304 | 43eb798d59b557c3d87c1402ce684b3fda1ad66bf7ec8021b0a43dc31ad9c572 |
| fonts/JetBrainsMono-Regular.woff2 | same | 2.304 | a9cb1cd82332b23a47e3a1239d25d13c86d16c4220695e34b243effa999f45f2 |
| fonts/JetBrainsMono-Medium.woff2 | same | 2.304 | 086c48dfbea9ddaff1320f7e09399b8e2924e88ce67453721255db3bdbb5a353 |
| fonts/JetBrainsMono-Bold.woff2 | same | 2.304 | c503cc5ec5f8b2c7666b7ecda1adf44bd45f2e6579b2eba0fc292150416588a2 |

Licenses: three.js MIT (vendor/three.LICENSE); Inter and JetBrains Mono SIL OFL 1.1 (fonts/*-OFL.txt).
