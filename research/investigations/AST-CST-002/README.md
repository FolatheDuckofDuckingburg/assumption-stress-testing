# AST-CST-002 — Hasse Link-Density Scaling in a Fixed 3+1D Causal Diamond

**Status:** Analytical scaling derivation with exploratory numerical verification  
**Area:** Causal set theory / Poisson sprinkling / random Hasse diagrams  
**Version:** 0.1.0

## Research question

How does the expected Hasse-link degree scale when the sprinkling density increases in a fixed-volume 3+1D Minkowski causal diamond? This matters because path-based observables depend on the Hasse graph, and assumptions about its edge count affect both asymptotic arguments and computational-complexity claims.

The limit studied here is specifically:

- fixed spacetime region: a 4D causal diamond of duration T;
- fixed geometry: flat Minkowski spacetime;
- increasing sprinkling density rho;
- N = rho V_D, with V_D = pi T^4 / 24.

This is a continuum limit in a fixed finite region. It is not the infinite-volume limit of Minkowski spacetime.

## Central-event derivation

Take the diamond

\[
D_T=\{(t,\mathbf{x}): |t|+r<T/2\},
\qquad r=|\mathbf{x}|,
\]

and condition on an event at its midpoint. A future event at proper-time separation tau and rapidity chi has Milne coordinates

\[
t=\tau\cosh\chi,\qquad r=\tau\sinh\chi.
\]

The diamond boundary imposes

\[
\tau e^\chi<T/2,
\qquad
0\leq\chi<\chi_c(\tau)
=\log\frac{T}{2\tau}.
\]

In 3+1D Minkowski spacetime, the Alexandrov interval volume for proper-time separation tau is

\[
V_4(\tau)=\frac{\pi}{24}\tau^4.
\]

A candidate pair is a Hasse link exactly when the open Alexandrov interval between its endpoints contains no other sprinkled points. For a Poisson process, this has probability

\[
P_{\rm link}(\tau)=
\exp\left(-\rho\frac{\pi}{24}\tau^4\right).
\]

The Milne volume element is

\[
dV=\tau^3\,d\tau\,\sinh^2\chi\,d\chi\,d\Omega_2.
\]

Therefore the expected number of future links from the central event is

\[
\Lambda_+(\rho)=
\rho\int_0^{T/2}\tau^3
e^{-\rho\pi\tau^4/24}
V_{\mathbb H^3}(\chi_c(\tau))\,d\tau,
\]

where

\[
V_{\mathbb H^3}(\chi)
=4\pi\int_0^\chi\sinh^2 u\,du
=\pi\sinh(2\chi)-2\pi\chi.
\]

At high density, the integral is dominated by tau of order rho^(-1/4), so chi_c is large. Its leading hyperbolic-volume term is

\[
V_{\mathbb H^3}(\chi_c)
\sim\frac{\pi}{2}e^{2\chi_c}
=\frac{\pi T^2}{8\tau^2}.
\]

Substituting this into the link-intensity integral gives

\[
\Lambda_+(\rho)
\sim \frac{\pi\rho T^2}{8}
\int_0^\infty\tau
e^{-\rho\pi\tau^4/24}\,d\tau.
\]

Using

\[
\int_0^\infty \tau e^{-a\tau^4}\,d\tau
=\frac{\sqrt{\pi}}{4\sqrt a},
\]

we obtain

\[
\boxed{
\Lambda_+(\rho)
\sim \frac{\pi\sqrt6}{16}T^2\sqrt\rho
=\frac{3\sqrt\pi}{4}\sqrt N.
}
\]

By time-reversal symmetry, the expected number of past links from the central event has the same leading asymptotic. Thus its expected total Hasse degree is

\[
\boxed{
\mathbb E[\deg(e_0)]
\sim \frac{3\sqrt\pi}{2}\sqrt N.
}
\]

This is a central-event result. It is not, by itself, the exact coefficient for the average degree over all elements in the diamond.

## Bulk scaling argument

For an event in a compact subregion strictly inside the diamond, a nonzero range of future null directions remains available out to a positive affine distance from the event. In the small-tau, large-rapidity regime, set lambda = tau exp(chi). Then

\[
\sinh^2\chi\,d\chi
\sim\frac{\lambda}{4\tau^2}\,d\lambda.
\]

The Milne factor tau^3 d tau consequently contributes a factor proportional to tau d tau. The link-intensity integral again contains

\[
\rho\int_0^\infty \tau e^{-c\rho\tau^4}\,d\tau
\propto\sqrt\rho.
\]

This can be made into a bulk-average scaling bound. Let D_{T/2} be the concentric causal diamond of duration T/2; it occupies exactly 1/16 of the 4-volume of D_T. For every x in D_{T/2}, the triangle inequality gives

\[
|t_x+\Delta t|+|\mathbf x+\Delta\mathbf x|
\leq |t_x|+|\mathbf x|+\Delta t+|\Delta\mathbf x|
< T/4+\lambda,
\]

where lambda = tau exp(chi) = Delta t + |Delta x|. Thus every future null displacement with lambda <= T/8 remains inside D_T, in every angular direction. For tau sufficiently small, the allowed rapidity range is chi <= log(T/(8 tau)), and the hyperbolic volume is bounded below by a positive constant times T^2/tau^2. This gives a uniform lower bound

\[
\Lambda_+(x)\geq c\,\rho T^2
\int_0^{T/(8e^2)}\tau e^{-\rho\pi\tau^4/24}\,d\tau
=\Omega(T^2\sqrt{\rho})
\]

for all x in D_{T/2}. Since this subdiamond contains a fixed positive fraction of the sprinkling, the average outdegree over the whole diamond is at least of order sqrt(rho).

For the upper bound, any two points in D_T have Delta t < T and |Delta x| < T, so lambda < 2T. The corresponding rapidity cutoff is at most log(2T/tau). Its hyperbolic volume is O(T^2/tau^2) at small tau. Substitution into the link-intensity integral gives O(T^2 sqrt(rho)); the remaining bounded-rapidity contribution is O(1). Therefore the average in-degree, out-degree, and total degree over the fixed diamond are all

\[
\boxed{\Theta(\sqrt{\rho})=\Theta(\sqrt N)}
\]

in the fixed-volume continuum limit. Consequently the expected number of Hasse edges is Theta(N^(3/2)), not O(N), in this limit.

The argument concerns the asymptotic Poisson process. Conditioning on exactly N points gives the binomial empty-interval probability (1 - V_I/V_D)^(N-2), which has the same exponential limit for the link intervals V_I=O(1/rho) that dominate the integral.

The exact bulk-averaged coefficient remains to be derived. The central-event coefficient must not be substituted for it.

## Exploratory numerical check

The accompanying script generates uniform sprinklings in D_T and computes the transitive reduction with an ancestor-bitset algorithm. It was checked against a direct brute-force transitive-reduction implementation on small causal sets.

Exploratory results from independent seeds:

| N | Seeds | Mean total degree | Sample SD | Mean degree / sqrt(N) |
|---:|---:|---:|---:|---:|
| 500 | 5 | 23.7736 | 1.8513 | 1.0632 |
| 1,000 | 5 | 35.1872 | 0.8937 | 1.1127 |
| 2,000 | 5 | 55.9430 | 1.6467 | 1.2509 |
| 4,000 | 5 | 84.7438 | 1.5342 | 1.3399 |
| 8,000 | 3 | 126.8905 | 0.4156 | 1.4187 |

These runs support a growing degree and are compatible with a square-root leading law plus finite-size corrections. They are not a precision exponent fit: the number of seeds is small, and the degree/sqrt(N) ratio has not reached a demonstrated plateau.

Reproduce with:

    python research/investigations/AST-CST-002/simulate_link_degree.py

Run the correctness tests with:

    python -m unittest discover -s research/investigations/AST-CST-002 -p "test_*.py" -v

## Why this matters for path observables

If the mean Hasse degree in the fixed-volume continuum limit is Theta(sqrt(N)), then the total number of Hasse edges is Theta(N^(3/2)), not O(N). A path-count recurrence may still be computed in time linear in N plus the number of edges once the Hasse graph is available, but the edge term is not O(N) in this limit.

This challenges any argument that assumes a constant expected link degree while taking N to infinity at fixed diamond volume. It does **not** determine the scaling exponent of a path-kurtosis or CJ observable: those depend on correlations and higher moments of path counts, not only on the mean edge count.

## Relation to current literature

Boguñá and Krioukov (2026) derive the Lorentz-invariant link-intensity measure in Milne coordinates and show how finite rapidity cutoffs affect link statistics in noncompact Minkowski spacetime. They distinguish the fixed-finite-volume continuum limit from the infinite-volume limit and show that different infinite-volume exhaustions need not agree.

The present central-event calculation uses a fixed finite causal diamond and an increasing-density limit. It is therefore not a direct restatement of their infinite-volume boundary-bias result. It uses the same link-intensity framework with the finite-diamond rapidity cutoff.

A separate 2026 Hasse-path curvature proposal states that the expected number of links per element is O(1) in its complexity discussion, while another project note gives a different degree-scaling heuristic. Those statements need to specify their limit and be reconciled with the fixed-volume calculation above before being used in a derivation of path-observable scaling.

## Specific consistency check against the CJ proposal

Alfyorov and Shnyukov's March 2026 paper, *Weyl curvature from the Hasse diagram: a parameter-free bridge formula for causal sets* (DOI: 10.5281/zenodo.19354508), fixes T=1 in its N-scaling study and varies N. In its computational-complexity section it states that, in a 4D Poisson sprinkling, the expected number of links per element is O(1), hence the number of Hasse edges is O(N).

The fixed-diamond continuum-limit calculation above gives a different asymptotic: the average degree is Theta(sqrt(N)), so the expected edge count is Theta(N^(3/2)). The two claims cannot both describe the same fixed-T, increasing-density limit. This is a consistency issue in the complexity assumption, not a demonstrated failure of the measured CJ-curvature relation.

The 2026 paper by Boguñá and Krioukov, *Sampling biases in sprinkled causal sets* (arXiv:2610.03247), is relevant because it writes the link-intensity measure in Milne coordinates and makes the rapidity cutoff explicit. Its noncompact infinite-volume bias result should not be conflated with the finite-diamond continuum limit used here.

## Path-count kernel and the remaining CJ obstacle

There is an exact first-moment representation for saturated Hasse paths. For fixed endpoints x<y, define the causal link kernel

\[
K_\rho(x,y)=
\mathbf 1_{x\prec y}\,
\rho\,e^{-\rho V(I(x,y))}.
\]

For a chain x=z_0 \prec z_1 \prec \cdots \prec z_m=y, the Alexandrov intervals I(z_{j-1},z_j) are pairwise disjoint. Therefore the Poisson empty-interval events are independent, and the probability that every consecutive pair is a link is the product of their link probabilities.

Let causal convolution be

\[
(A*B)(x,y)=\int_{x\prec z\prec y}A(x,z)B(z,y)\,dV(z).
\]

Then the expected number of saturated paths from fixed x to fixed y is

\[
R_\rho(x,y)=\frac1\rho
\sum_{m\geq1}K_\rho^{*m}(x,y),
\]

and, conditioning on a sprinkled endpoint y,

\[
\mathbb E[p_\downarrow(y)]
=
1+\int_{D_T\cap J^-(y)}
\sum_{m\geq1}K_\rho^{*m}(x,y)\,dV(x).
\]

This representation is a starting point for analysing the path counts. It is not yet a solution for CJ. The CJ observable uses a covariance involving the logarithm of the product of past and future path counts, and a squared *coupled curved-minus-flat response*. Its expectation depends on the joint fluctuations of path counts, including correlations between paths that share vertices or overlap in their empty-interval constraints. The first-moment kernel alone cannot determine those quantities.

**This is the current mathematical wall:** the link-degree asymptotic is controlled, but a closed or tractable expression for the joint second- and higher-order path-count fluctuations in the fixed 4D diamond has not been derived here. Without that, deriving the CJ N-exponent from first principles would be speculation.

## Limitations and next steps

1. Derive a rigorous uniform lower and upper bound for the bulk-averaged link degree.
2. Derive the exact leading coefficient after averaging over the entire diamond or a specified bulk window.
3. Increase the seed count and extend the N range; fit sqrt(N), N^alpha, and sqrt(N) times logarithmic corrections without selecting a model in advance.
4. Repeat with different bulk-window definitions and report the window dependence.
5. Only then test how the degree scaling enters path-count moments and the CJ covariance.
6. Do not infer the CJ exponent from the link-degree exponent.

## Selected references

- M. Boguñá and D. Krioukov, “Sampling biases in sprinkled causal sets,” arXiv:2610.03247 (2026).
- S. Surya, “The causal set approach to quantum gravity,” *Living Reviews in Relativity* 22, 5 (2019), DOI: 10.1007/s41114-019-0023-1.
- D. Rideout and R. Sorkin, “A classical sequential growth dynamics for causal sets,” *Phys. Rev. D* 61, 024002 (1999), for the causal-set framework and link structure.

**Status:** The central-event leading asymptotic is derived. The bulk-average coefficient, the complete simulation study, and the effect on CJ scaling remain open. No new quantum-gravity prediction is claimed.
