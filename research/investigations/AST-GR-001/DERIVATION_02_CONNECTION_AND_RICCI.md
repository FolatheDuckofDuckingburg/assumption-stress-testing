# AST-GR-001 — Derivation 02: Connection and Vacuum Ricci Tensor

**Status:** Hand-derived baseline; independent symbolic verification pending  
**Study:** AST-GR-001 — Schwarzschild Spacetime  
**Predecessor:** DERIVATION_01_METRIC_AND_SYMMETRIES.md

## 1. Conventions

Use signature $(-,+,+,+)$, coordinates $(t,r,\theta,\phi)$, geometrized units $G=c=1$, and

\[
f(r)=1-\frac{2M}{r},\qquad r>2M.
\]

The metric is $g_{\mu\nu}=\operatorname{diag}(-f,f^{-1},r^2,r^2\sin^2\theta)$.

For this note, define
\[
R^\rho{}_{\sigma\mu\nu}
=\partial_\mu\Gamma^\rho{}_{\nu\sigma}
-\partial_\nu\Gamma^\rho{}_{\mu\sigma}
+\Gamma^\rho{}_{\mu\alpha}\Gamma^\alpha{}_{\nu\sigma}
-\Gamma^\rho{}_{\nu\alpha}\Gamma^\alpha{}_{\mu\sigma},
\]
and $R_{\sigma\nu}=R^\rho{}_{\sigma\rho\nu}$.
Changing the Riemann sign convention changes the sign of the Riemann and Ricci tensors, but not the conclusion that the vacuum Ricci tensor vanishes.

## 2. Christoffel symbols

The connection is calculated from
\[
\Gamma^\rho{}_{\mu\nu}
=\frac12 g^{\rho\lambda}
(\partial_\mu g_{\lambda\nu}
+\partial_\nu g_{\lambda\mu}
-\partial_\lambda g_{\mu\nu}).
\]

The nonzero coordinate components, up to symmetry in the lower indices, are
\[
\begin{aligned}
\Gamma^t{}_{tr}&=\frac{f'}{2f}=\frac{M}{r^2f},\\
\Gamma^r{}_{tt}&=\frac{ff'}{2}=\frac{Mf}{r^2},\\
\Gamma^r{}_{rr}&=-\frac{f'}{2f}=-\frac{M}{r^2f},\\
\Gamma^r{}_{\theta\theta}&=-rf,\\
\Gamma^r{}_{\phi\phi}&=-rf\sin^2\theta,\\
\Gamma^\theta{}_{r\theta}&=\frac1r,\\
\Gamma^\phi{}_{r\phi}&=\frac1r,\\
\Gamma^\theta{}_{\phi\phi}&=-\sin\theta\cos\theta,\\
\Gamma^\phi{}_{\theta\phi}&=\cot\theta.
\end{aligned}
\]
Here $f'=df/dr=2M/r^2$. Every component obtained by exchanging the two lower indices is equal to the listed component. All other coordinate components vanish.

These are coordinate components in Schwarzschild coordinates; their coordinate singular behaviour at a chart boundary is not, by itself, an invariant curvature statement.

## 3. Ricci tensor reduction

Substituting the connection into the stated Riemann and Ricci definitions, the independent potentially nonzero diagonal Ricci components reduce to
\[
\begin{aligned}
R_{tt}&=f\left(\frac{f''}{2}+\frac{f'}{r}\right),\\
R_{rr}&=-\frac1f\left(\frac{f''}{2}+\frac{f'}{r}\right),\\
R_{\theta\theta}&=1-f-rf',\\
R_{\phi\phi}&=\sin^2\theta\,(1-f-rf').
\end{aligned}
\]
The off-diagonal components vanish for this static, diagonal, spherically symmetric metric. The displayed reductions are intermediate expressions to be independently checked against a direct component calculation.

For the Schwarzschild function,
\[
f'=\frac{2M}{r^2},\qquad f''=-\frac{4M}{r^3}.
\]
Therefore,
\[
\frac{f''}{2}+\frac{f'}r
=-\frac{2M}{r^3}+\frac{2M}{r^3}=0,
\]
and
\[
1-f-rf'
=1-\left(1-\frac{2M}{r}\right)
-r\left(\frac{2M}{r^2}\right)=0.
\]
Consequently all displayed Ricci components vanish:
\[
\boxed{R_{\mu\nu}=0\qquad (r>2M).}
\]

This verifies Ricci-flatness of the stated exterior metric under the conventions above. It does not derive the metric from the Einstein field equations, prove uniqueness of the Schwarzschild solution, or establish anything about matter sources at the central body.

## 4. Assumption and scope ledger

| Item | Role in this calculation | Status |
|---|---|---|
| Static, spherically symmetric diagonal metric | Defines the ansatz used | Assumed |
| Schwarzschild function $f=1-2M/r$ | Specific metric coefficient | Specified input |
| Vacuum exterior | Target field-equation condition | Checked through $R_{\mu\nu}=0$ |
| $r>2M$ | Schwarzschild-coordinate exterior chart | Declared domain |
| Signature $(-,+,+,+)$ | Sign convention | Declared |
| Geometrized units | Unit convention | Declared |
| Riemann sign convention | Curvature convention | Declared |

The vacuum check is conditional on the metric ansatz and domain. It is not an independent derivation of the ansatz from symmetry assumptions.

## 5. Validation still required

1. Independently recompute the listed Christoffel symbols from the metric.
2. Independently contract the Riemann tensor to recover the four Ricci expressions.
3. Check selected Riemann components and curvature symmetries.
4. Compute the Kretschmann scalar and verify its dimensions and radial dependence.
5. Repeat the vacuum check in an independent symbolic or hand calculation.

Until those checks are completed, this note is a hand-derived baseline with independent verification pending, not a machine-verified result.

## 6. Next derivation

Calculate the Riemann tensor components and the Kretschmann invariant. Use the invariant to distinguish the coordinate behaviour at $r=2M$ from the curvature singularity at $r=0$.
