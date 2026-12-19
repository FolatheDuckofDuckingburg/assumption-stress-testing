# AST-GR-001 — Derivation 03: Curvature Invariant and the Schwarzschild Horizon

**Status:** Hand-derived baseline; independent symbolic verification pending  
**Study:** AST-GR-001 — Schwarzschild Spacetime  
**Predecessor:** DERIVATION_02_CONNECTION_AND_RICCI.md

## 1. Purpose

The Schwarzschild-coordinate metric has coefficient functions containing $f^{-1}$, where $f=1-2M/r$. The coordinate chart is singular at $r=2M$. A coordinate expression alone cannot determine whether this is a physical curvature singularity. This note uses the Kretschmann scalar

\[
K=R_{\alpha\beta\gamma\delta}R^{\alpha\beta\gamma\delta}
\]

to make the distinction invariantly.

## 2. Orthonormal-frame curvature components

For a static orthonormal frame in the Schwarzschild exterior, the independent nonzero Riemann components have magnitudes

\[
\left\{
\frac{2M}{r^3},
\frac{M}{r^3},
\frac{M}{r^3},
\frac{M}{r^3},
\frac{M}{r^3},
\frac{2M}{r^3}
\right\}.
\]

With the Riemann convention stated in DERIVATION_02, one consistent ordering of the independent components is

\[
\begin{aligned}
R_{\hat 0\hat 1\hat 0\hat 1}&=-\frac{2M}{r^3},&
R_{\hat 0\hat 2\hat 0\hat 2}&=\frac{M}{r^3},&
R_{\hat 0\hat 3\hat 0\hat 3}&=\frac{M}{r^3},\\
R_{\hat 1\hat 2\hat 1\hat 2}&=-\frac{M}{r^3},&
R_{\hat 1\hat 3\hat 1\hat 3}&=-\frac{M}{r^3},&
R_{\hat 2\hat 3\hat 2\hat 3}&=\frac{2M}{r^3}.
\end{aligned}
\]

The hats denote orthonormal-frame indices. The signs depend on the stated curvature convention and frame ordering; the scalar contraction below is insensitive to an overall Riemann sign reversal.

## 3. Kretschmann scalar

The Riemann tensor symmetries mean each independent plane component contributes four equal squared terms to the full contraction. In an orthonormal frame, raising all four indices does not change the square of these components. Therefore

\[
\begin{aligned}
K
&=4\left[
\left(\frac{2M}{r^3}\right)^2
+4\left(\frac{M}{r^3}\right)^2
+\left(\frac{2M}{r^3}\right)^2
\right]\\
&=4\left(4+4+4\right)\frac{M^2}{r^6}\\
&=\boxed{\frac{48M^2}{r^6}}.
\end{aligned}
\]

Restoring ordinary units, with $M_{\rm phys}$ denoting the physical mass,

\[
\boxed{
K=\frac{48G^2M_{\rm phys}^2}{c^4r^6}
}.
\]

The dimensions are $[K]=\text{length}^{-4}$, as required for a quadratic contraction of curvature.

## 4. Horizon versus curvature singularity

For a positive mass parameter, the Schwarzschild-coordinate horizon radius is $r_s=2M$ in geometrized units. Evaluating the invariant there gives

\[
K(2M)=\frac{48M^2}{(2M)^6}
=\frac{3}{4M^4},
\]

which is finite for $M>0$. Thus $r=2M$ is not a curvature singularity. The divergence of the Schwarzschild-coordinate metric coefficients there is a coordinate singularity of this chart; a horizon-regular coordinate system is needed to describe the geometry smoothly across that surface.

At the centre,

\[
\lim_{r\to0^+}K=+\infty
\qquad (M>0).
\]

The divergence of a scalar curvature invariant establishes that $r=0$ is a genuine curvature singularity of the Schwarzschild solution.

## 5. What this establishes—and what it does not

**Established within this calculation:** the stated Schwarzschild curvature invariant is finite at $r=2M$ and diverges as $r\to0^+$ for positive $M$.

**Not established here:** maximal analytic extension, global causal structure, geodesic completeness, or the physical formation of a black hole. Those require additional analysis and should not be inferred solely from this scalar invariant.

## 6. Validation still required

1. Independently calculate the orthonormal-frame Riemann components from the connection.
2. Verify the contraction directly, including Lorentzian index-raising signs.
3. Check the result in a second coordinate or tetrad calculation.
4. Confirm the restored-units expression dimensionally.
5. Keep the distinction between a finite invariant at the horizon and regularity of a chosen coordinate chart explicit.

This is a hand-derived baseline, not a machine-verified result. The independent symbolic verification remains pending.

## 7. Next derivation

Use the geodesic first integral from DERIVATION_01 to derive the effective potentials for timelike and null geodesics. Then derive circular-orbit conditions before analyzing stability, the photon sphere, and the ISCO.
