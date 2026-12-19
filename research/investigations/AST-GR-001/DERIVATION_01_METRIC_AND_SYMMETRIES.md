# AST-GR-001 — Derivation 01: Metric Algebra and Geodesic Symmetries

**Status:** Derived baseline; independent review pending  
**Study:** AST-GR-001 — Schwarzschild Spacetime  
**Scope of this note:** Metric components, inverse, determinant, Killing symmetries, and the first-integral form of geodesic motion. This note does not calculate curvature tensors or establish the Schwarzschild metric from the field equations.

## 1. Conventions and domain

Use signature $(-,+,+,+)$, coordinates $(t,r,\theta,\phi)$, and geometrized units $G=c=1$. The parameter $M$ therefore has dimensions of length; when restoring ordinary units, $M$ in these formulae means $GM_{\rm phys}/c^2$.

Define

\[
f(r)=1-\frac{2M}{r}.
\]

In the exterior Schwarzschild coordinate chart considered here, $r>2M$. The line element is

\[
ds^2=-f\,dt^2+f^{-1}\,dr^2+r^2\,d\theta^2
+r^2\sin^2\theta\,d\phi^2.
\]

The exterior restriction is a scope choice for this first derivation, not a claim that the Schwarzschild spacetime ends at $r=2M$.

## 2. Metric and inverse metric

In the coordinate order $(t,r,\theta,\phi)$, the metric is diagonal:

\[
(g_{\mu\nu})=
\begin{pmatrix}
-f&0&0&0\\
0&f^{-1}&0&0\\
0&0&r^2&0\\
0&0&0&r^2\sin^2\theta
\end{pmatrix}.
\]

For a diagonal matrix, the inverse is obtained by taking the reciprocal of each nonzero diagonal entry. Thus

\[
(g^{\mu\nu})=
\begin{pmatrix}
-f^{-1}&0&0&0\\
0&f&0&0\\
0&0&r^{-2}&0\\
0&0&0&(r^2\sin^2\theta)^{-1}
\end{pmatrix}.
\]

The matrix product is the identity: each diagonal product is
$(-f^{-1})(-f)=1$, $f^{-1}f=1$, $r^2r^{-2}=1$, and
$(r^2\sin^2\theta)(r^2\sin^2\theta)^{-1}=1$.
All off-diagonal entries vanish. Therefore
$g^{\mu\alpha}g_{\alpha\nu}=\delta^\mu{}_\nu$ wherever this coordinate chart is nonsingular.

The determinant of a diagonal matrix is the product of its diagonal entries:

\[
g=(-f)(f^{-1})(r^2)(r^2\sin^2\theta)
=-r^4\sin^2\theta.
\]

The cancellation of $f$ is useful, but the determinant expression still vanishes at the polar coordinate axes. That is a coordinate degeneracy of spherical coordinates, not by itself evidence of a curvature singularity.

## 3. Killing symmetries and conserved quantities

The metric coefficients do not depend explicitly on $t$ or $\phi$. Hence the coordinate vector fields

\[
\xi_{(t)}^\mu=(\partial_t)^\mu,
\qquad
\xi_{(\phi)}^\mu=(\partial_\phi)^\mu
\]

are Killing vector fields in this chart.

For an affinely parametrized geodesic with tangent
$u^\mu=dx^\mu/d\lambda$, contraction of the geodesic momentum
$p_\mu=g_{\mu\nu}u^\nu$ with a Killing vector is constant along the geodesic. Define

\[
E=-p_t=f\,\frac{dt}{d\lambda},
\qquad
L=p_\phi=r^2\sin^2\theta\,\frac{d\phi}{d\lambda}.
\]

The sign in the definition of $E$ is conventional and makes the usual future-directed exterior timelike geodesics have positive $E$. For timelike motion parametrized by proper time, these are specific energy and specific angular momentum (per unit rest mass). For null motion, their normalization depends on the affine parameter, while ratios such as $L/E$ are invariant under constant affine rescaling.

Spherical symmetry allows the orbital plane of a non-radial geodesic to be chosen as the equatorial plane by a spatial rotation. In that choice,

\[
\theta=\frac{\pi}{2},\qquad \frac{d\theta}{d\lambda}=0,
\]

and the angular first integral becomes
$L=r^2\,d\phi/d\lambda$. Radial geodesics ($L=0$) can be treated separately; their motion does not select a unique orbital plane.

## 4. Geodesic normalization and radial first integral

For timelike geodesics parametrized by proper time, set $\kappa=1$; for null geodesics with an affine parameter, set $\kappa=0$. The normalization is

\[
g_{\mu\nu}u^\mu u^\nu=-\kappa.
\]

In the equatorial plane this gives

\[
-f\left(\frac{dt}{d\lambda}\right)^2
+f^{-1}\left(\frac{dr}{d\lambda}\right)^2
+r^2\left(\frac{d\phi}{d\lambda}\right)^2
=-\kappa.
\]

Substituting the conserved quantities
$dt/d\lambda=E/f$ and $d\phi/d\lambda=L/r^2$,

\[
-\frac{E^2}{f}
+\frac{1}{f}\left(\frac{dr}{d\lambda}\right)^2
+\frac{L^2}{r^2}
=-\kappa.
\]

Multiplying by $f$ and rearranging yields

\[
\boxed{
\left(\frac{dr}{d\lambda}\right)^2
=E^2-f(r)\left(\kappa+\frac{L^2}{r^2}\right)
}.
\]

This is a first integral of geodesic motion. It is not yet an analysis of circular-orbit stability: that requires differentiating or otherwise analyzing the effective potential with the appropriate fixed constants and parameterization.

## 5. Checks and limits of this derivation

- **Inverse check:** $g^{\mu\alpha}g_{\alpha\nu}=\delta^\mu{}_\nu$ in the nonsingular coordinate domain.
- **Signature:** for $r>2M$, $f>0$, so the diagonal signs are $(-,+,+,+)$.
- **Determinant:** $g=-r^4\sin^2\theta$, consistent with the stated signature and spherical coordinates.
- **Symmetry:** time-translation and axial-rotation invariance yield conserved $E$ and $L$.
- **Normalization:** timelike and null cases remain distinct through $\kappa$.
- **No curvature claim:** neither $R_{\mu\nu}=0$ nor a Kretschmann scalar has been computed here.
- **No stability claim:** the ISCO and photon-sphere radii have not been derived here.

## 6. Next derivation

Compute the Christoffel symbols from the metric, then use them to construct and independently check the curvature tensor and the vacuum Ricci tensor. Keep sign conventions explicit and compare symbolic output against hand-checked components before recording a curvature result.

## 7. References and provenance

This note is an original algebraic derivation from the metric and conventions stated above. It is not a substitute for a cited derivation of the Schwarzschild solution from the vacuum Einstein field equations. Add the chosen textbook or primary-source references, including edition and equation/page locators, to the study bibliography before treating this as a literature-grounded derivation.
