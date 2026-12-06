These are the release notes for SymPy 1.10. You can also find release notes for
[[previous versions|https://github.com/sympy/sympy/wiki/Release-Notes]].

SymPy 1.10 was released on 6th March 2022.

This version of SymPy has been tested on Python 3.7, 3.8, 3.9, 3.10 and
PyPy 3.8. See our [Python version support
policy](https://github.com/sympy/sympy/wiki/Python-version-support-policy) for
more information on when we plan to drop support for older Python versions.

Note in particular that SymPy 1.5.1 was the last release to support Python 2.7. SymPy 1.10 will not work on Python 2.7. Python 2.7 users should install SymPy 1.5.1 and will not be able to install any further SymPy updates without updating to Python 3.

Install SymPy with

    pip install -U sympy

or if you use Anaconda

    conda install sympy

## Highlights

There are many changes in 1.10 (see below).

* The SymPy [documentation](https://docs.sympy.org/latest/index.html) is now organized into helpful categories, based on the [Diátaxis Framework ](https://diataxis.fr/). This work is due to the [Joannah Nanjekye's 2021 Season of Docs project](https://github.com/sympy/sympy/wiki/GSoD-2021-Report-Joannah-Nanjekye:-Reorganizing-the-SymPy-Documentation).

* The Laplace transform computations has become much more powerful using a rule-based system. ([#22376](https://github.com/sympy/sympy/pull/22376) by [@hanspi42](https://github.com/hanspi42))

## Backwards compatibility breaks and deprecations

* All active deprecations in SymPy have been revamped. The deprecation warning messages are now more informative, and the [active deprecations](https://docs.sympy.org/latest/explanation/active-deprecations.html) page in the documentation lists all active deprecations and gives more details about them. Additionally, our [deprecation policy](https://docs.sympy.org/latest/guides/contributing/deprecations.html) has been moved to the documentation, and updated to formally state that all deprecations will last for **at least 1 year**.

* A number of classes and functions have been moved to better locations mostly to resolve problems with cyclic imports within the SymPy codebase. Most of these are deprecated and will emit a warning, although for some rare cases, there may have been moves without a deprecation. Code that imports these classes and functions from the precise module where they are defined either needs to be updated or should be changed to use a generic import. For example the `ordered` function is intended to be imported as `from sympy import ordered`. However it was also possible to import it as `from sympy.utilities.iterables import ordered`. Since it has now moved a fully qualified import would be `from sympy.code.sorting import ordered` although importing in this way is still discouraged. Importing from `sympy.utilities.iterables` now returns a stub function that will emit a deprecation warning when called. In a future release the stub function will likely be removed so that `from sympy.utilities.iterables import ordered` will give an `ImportError`. The intended import `from sympy import ordered` continues to work with all SymPy versions and will not give any warning or error.

* BREAKING: removed the since long deprecated `densearith`, `densesolve`, and `densetools` ([#22949](https://github.com/sympy/sympy/pull/22949) by [@oscargus](https://github.com/oscargus))

* BREAKING CHANGE: `core.trace` with class `Tr` moved to `physics.quantum.trace`. ([#22297](https://github.com/sympy/sympy/pull/22297) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr)).

## Changes


* combinatorics
  * `Subset` is now no longer a subclass of `Basic`. ([#22421](https://github.com/sympy/sympy/pull/22421) by [@ThePauliPrinciple](https://github.com/ThePauliPrinciple))

  * bug fix: comparisons between `Subset`s no longer always return `True`. ([#22421](https://github.com/sympy/sympy/pull/22421) by [@ThePauliPrinciple](https://github.com/ThePauliPrinciple))

  *  Added fifth Schur number (160) and better lower bounds. ([#22225](https://github.com/sympy/sympy/pull/22225) by [@oscargus](https://github.com/oscargus))

  * Corrected documentation for Disjoint Cycle notation. ([#20719](https://github.com/sympy/sympy/pull/20719) by [@lastcodestanding](https://github.com/lastcodestanding))

* concrete
  * A `Sum` can now be rewritten as a `Product`. ([#22331](https://github.com/sympy/sympy/pull/22331) by [@oscargus](https://github.com/oscargus))

  * free symbols appearing only in expressions of variables of integration, summation, ... no longer reported as free symbols ([#22541](https://github.com/sympy/sympy/pull/22541) by [@smichr](https://github.com/smichr))

  * fixed an issue with the use of Range (with an argument of -oo) as s Sum/Product variable range ([#22363](https://github.com/sympy/sympy/pull/22363) by [@smichr](https://github.com/smichr))

  * Performing `evalf` on some `Sum` no longer leads to comparison errors. ([#22284](https://github.com/sympy/sympy/pull/22284) by [@oscargus](https://github.com/oscargus))

* core
  - a matching issue related to matching of a leading sign on products was fixed ([#22799](https://github.com/sympy/sympy/pull/22799) by [@smichr](https://github.com/smichr))

  * Previously, `Basic` considered arguments that evaluate equal, but do not have the same type (e.g. `1.0 == 1`), to be equal for the purposes of determining structural equality of `Basic`s. This is no longer the case and `Basic`s equality comparison now works the same as that of `Expr`. ([#22651](https://github.com/sympy/sympy/pull/22651) by [@ThePauliPrinciple](https://github.com/ThePauliPrinciple))

  * `uniquely_named_symbol` uses `compare` (default `str`) to get the string name of the passed `xname` ([#22669](https://github.com/sympy/sympy/pull/22669) by [@smichr](https://github.com/smichr))

  * to query whether a object appears as a non-bound object, use `expr.has_free(obj)` ([#22539](https://github.com/sympy/sympy/pull/22539) by [@smichr](https://github.com/smichr))

  - A bug that sometimes lead to an InconstentAssumptions exception being raised in code that uses the same SymPy object in multiple threads was fixed. ([#22548](https://github.com/sympy/sympy/pull/22548) by [@ayushbisht2001](https://github.com/ayushbisht2001))

  * nan is returned for any power (with exponent not 0 or 1) with infinite real and imaginary portions, e.g. 1/(oo + I*oo)->nan ([#22516](https://github.com/sympy/sympy/pull/22516) by [@smichr](https://github.com/smichr))

  - Handling of power substitutions like `(1/x).subs(x**2, y)` was made more robust. This indirectly fixed problems leading to incorrect evaluation of integrals. ([#22052](https://github.com/sympy/sympy/pull/22052) by [@oscarbenjamin](https://github.com/oscarbenjamin) and [@smichr](https://github.com/smichr))

  * `nfloat` will no longer change args of user-defined functions to Float; solutions from solve may differ ([#22528](https://github.com/sympy/sympy/pull/22528) by [@smichr](https://github.com/smichr))

  * canonical will recurse into Relational args in Eq and Ne so `Eq(y<x,x>y).canonical -> True` ([#22483](https://github.com/sympy/sympy/pull/22483) by [@smichr](https://github.com/smichr) and [@sympy](https://github.com/sympy))

  * a Float(0) is retained during negation and simplification ([#22441](https://github.com/sympy/sympy/pull/22441) by [@smichr](https://github.com/smichr))

  * Float(0)**-oo is now zoo instead of oo ([#22441](https://github.com/sympy/sympy/pull/22441) by [@smichr](https://github.com/smichr))

  * there is better detection of small (|x| < 1) and large numbers raised to oo or -oo ([#22441](https://github.com/sympy/sympy/pull/22441) by [@smichr](https://github.com/smichr))

  * subs will handle +/-oo and zoo before other replacements to help guard against evaluating indeterminate forms ([#22441](https://github.com/sympy/sympy/pull/22441) by [@smichr](https://github.com/smichr))

  * Evaluation of expressions involving zoo is now handled properly in evalf without raising obscure exceptions. ([#22211](https://github.com/sympy/sympy/pull/22211) by [@eagleoflqj](https://github.com/eagleoflqj))

  * BREAKING CHANGE: `core.trace` with class `Tr` moved to `physics.quantum.trace`. ([#22297](https://github.com/sympy/sympy/pull/22297) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

  * `Expr.could_extract_minus_sign` is strictly literal about removing a leading sign on Mul or canonically preferring `-a` over `a` based on the explicit sign of each term (not on the net sign of each factor of the term) ([#22232](https://github.com/sympy/sympy/pull/22232) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

  * `exp` is handled the same as `Pow` wrt `extract_multiplicatively` ([#22270](https://github.com/sympy/sympy/pull/22270) by [@smichr](https://github.com/smichr))

  * fixed bug in mul.py related to sign of `zoo`. ([#22281](https://github.com/sympy/sympy/pull/22281) by [@praneethratna](https://github.com/praneethratna) and [@smichr](https://github.com/smichr))

  * added a functionality for count_ops to distinguish user-defined functions from other types of objects. ([#22229](https://github.com/sympy/sympy/pull/22229) by [@praneethratna](https://github.com/praneethratna))

  * Expr.coeff improved in handling of non-commutative sums ([#22140](https://github.com/sympy/sympy/pull/22140) by [@smichr](https://github.com/smichr) and [@t-ens](https://github.com/t-ens))

  * `match` no longer throws are exception for certain relationals. ([#22047](https://github.com/sympy/sympy/pull/22047) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

  * multiplying an Add by a Rational will now yield a fully evaluated expression ([#22036](https://github.com/sympy/sympy/pull/22036) by [@smichr](https://github.com/smichr))

* functions
  * Fixed a bug with the indefinite integral of trigonometric functions with respect to a different variable in `manualintegrate.py' ([#22765](https://github.com/sympy/sympy/pull/22765) by [@ddtcode](https://github.com/ddtcode))

  * bug fixed for simplification of Piecewise expressions ([#22751](https://github.com/sympy/sympy/pull/22751) by [@smichr](https://github.com/smichr))

  * condition of Piecewise which are univariate are made more canonical (redundant conditions removed) ([#22751](https://github.com/sympy/sympy/pull/22751) by [@smichr](https://github.com/smichr))

  * fixed a bug with integrating certain piecewise functions ([#22540](https://github.com/sympy/sympy/pull/22540) by [@NikhilSDate](https://github.com/NikhilSDate))

  * Added a function `Rem` to find remainder with same sign as the dividend (`Mod` has same sign as divisor). ([#22347](https://github.com/sympy/sympy/pull/22347) by [@gurpartap0306](https://github.com/gurpartap0306) and [@smichr](https://github.com/smichr))

  * combinatorial numbers enumeration function for deranngements, nD, added that is similar to nP, nC and nT. ([#21903](https://github.com/sympy/sympy/pull/21903) by [@rathmann](https://github.com/rathmann) and [@smichr](https://github.com/smichr))

  * arg will no longer nest past 3 levels for generic arg; 2 level for real arg ([#22402](https://github.com/sympy/sympy/pull/22402) by [@smichr](https://github.com/smichr))

  * Piecewise.eval is faster: removed steps that should be in simplification ([#22286](https://github.com/sympy/sympy/pull/22286) by [@smichr](https://github.com/smichr))

  * Some functions were numerically evaluated at incorrect precision. ([#22325](https://github.com/sympy/sympy/pull/22325) by [@oscargus](https://github.com/oscargus))

  * Piecewise will always process True/False conditions, even if `evaluate=False` ([#22319](https://github.com/sympy/sympy/pull/22319) by [@smichr](https://github.com/smichr))

  * Piecewise will use global `evaluate` setting if present ([#22319](https://github.com/sympy/sympy/pull/22319) by [@smichr](https://github.com/smichr))

  * Better zero detection for `LambertW` and some hyperbolic and trigonometric functions. ([#21979](https://github.com/sympy/sympy/pull/21979) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

  * Better assumption support for error functions. ([#22261](https://github.com/sympy/sympy/pull/22261) by [@oscargus](https://github.com/oscargus))

  * `piecewise_fold` has the option to avoid evaluation ([#22196](https://github.com/sympy/sympy/pull/22196) by [@smichr](https://github.com/smichr))

  - Conjugate class now has an inverse method so it should work better in the solvers. ([#20720](https://github.com/sympy/sympy/pull/20720) by [@kc611](https://github.com/kc611))

  * Improve sign(..., evaluate=False).doit(). ([#22098](https://github.com/sympy/sympy/pull/22098) by [@eagleoflqj](https://github.com/eagleoflqj))

* geometry
  * `projection` method of `line.py` now returns EmptySet when there is no projection of one entity onto another. ([#22817](https://github.com/sympy/sympy/pull/22817) by [@praneethratna](https://github.com/praneethratna))

  * Fixed issue when `with evaluate(False)` for `Point2D`. ([#22714](https://github.com/sympy/sympy/pull/22714) by [@oscargus](https://github.com/oscargus))

  * `Line` class can now define horizontal and vertical lines using `Eq` ([#22369](https://github.com/sympy/sympy/pull/22369) by [@praneethratna](https://github.com/praneethratna))

* integrals
  * The Laplace transform is now rule-based, can transform a far wider range of expressions, and works better with undefined functions, including the ability to transform differential equations. ([#22376](https://github.com/sympy/sympy/pull/22376) by [@hanspi42](https://github.com/hanspi42))

  * Minor fix in case of constant gcd in Risch. ([#22283](https://github.com/sympy/sympy/pull/22283) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

  * a bug in indefinite meijerg integration was fixed ([#22196](https://github.com/sympy/sympy/pull/22196) by [@smichr](https://github.com/smichr))

* logic
  * Function `gateinputcount` added to returns the total number of inputs for all classes corresponding to gates in the expression. ([#21973](https://github.com/sympy/sympy/pull/21973) by [@oscarbenjamin](https://github.com/oscarbenjamin) and [@oscargus](https://github.com/oscargus))

  * Improved simplification of Boolean expressions with relations. ([#22585](https://github.com/sympy/sympy/pull/22585) by [@oscargus](https://github.com/oscargus))

  * `simplify_logic` is faster. ([#22576](https://github.com/sympy/sympy/pull/22576) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

  * Many more functions added to documentation. ([#22222](https://github.com/sympy/sympy/pull/22222) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

  * `integer_to_term` will now raise an error for negative args or when the requested size is too small; use of `ibin` is recommended ([#22301](https://github.com/sympy/sympy/pull/22301) by [@smichr](https://github.com/smichr))

* matrices
  * BREAKING: removed the since long deprecated `densearith`, `densesolve`, and `densetools` ([#22949](https://github.com/sympy/sympy/pull/22949) by [@oscargus](https://github.com/oscargus))

  * Fixed bug when collapsing inverse block matrices ([#22544](https://github.com/sympy/sympy/pull/22544) by [@Franck2111](https://github.com/Franck2111))

  - Matrix calculus is now supported through the matrix expression derivative algorithm. Derivatives of matrix expressions are now computed in the array expressions module. The result is therefore able to represent higher dimensional arrays. If trivial dimensions are present, an attempt is made at converting the resulting array expression back to matrix expression (that is, a matrix virtually equivalent to the 4-dimensional array, if it can be found). ([#22476](https://github.com/sympy/sympy/pull/22476) by [@Upabjojr](https://github.com/Upabjojr))

  * `SparseMatrix` can now be imported from `sympy.matrices.sparse` like `Matrix` can be imported from `dense`; both can still be imported from `sympy.matrices` ([#22370](https://github.com/sympy/sympy/pull/22370) by [@smichr](https://github.com/smichr))

  * Access the Hermite normal form function from polys ([#22233](https://github.com/sympy/sympy/pull/22233) by [@skieffer](https://github.com/skieffer))

  * It is now possible to use `.det()` on matrix symbols and matrix expressions. ([#22114](https://github.com/sympy/sympy/pull/22114) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

* ntheory
  * `perfect_power` now only raises a ValueError for non-Rational input ([#22672](https://github.com/sympy/sympy/pull/22672) by [@smichr](https://github.com/smichr))

  * Improved the performance of the `is_square(n)` function. ([#22431](https://github.com/sympy/sympy/pull/22431) by [@sweeneyde](https://github.com/sweeneyde))

* parsing
  * corrected parsing error that happened when when local_dict value was None ([#22829](https://github.com/sympy/sympy/pull/22829) by [@smichr](https://github.com/smichr))

  * parse_expr converts builtin abs, max, min, pow to sympy functions ([#22169](https://github.com/sympy/sympy/pull/22169) by [@eagleoflqj](https://github.com/eagleoflqj))

  * strings 'all' and 'implicit' can be passed to select commonly used transformations; `T` can be sliced to give desired transformations for `parse_expr` ([#22255](https://github.com/sympy/sympy/pull/22255) by [@smichr](https://github.com/smichr))

  * Support evaluate=False for common functions in parse_expr. ([#22098](https://github.com/sympy/sympy/pull/22098) by [@eagleoflqj](https://github.com/eagleoflqj))

* physics.control
  * `pole_zero_plot` now supports complex-valued transfer functions. ([#22775](https://github.com/sympy/sympy/pull/22775) by [@oscargus](https://github.com/oscargus))

* physics.optics
  * changed Medium to inherit from Basic instead of Symbol ([#22696](https://github.com/sympy/sympy/pull/22696) by [@NikhilSDate](https://github.com/NikhilSDate))

  - lens_makers_formula() in sympy/physics/optics/utils.py can now calculate focal length of thick and plano lenses. ([#20169](https://github.com/sympy/sympy/pull/20169) by [@sidhu1012](https://github.com/sidhu1012))

* physics.quantum
  * Minor error fix in `period_find` ([#20506](https://github.com/sympy/sympy/pull/20506) by [@RDxR10](https://github.com/RDxR10))

* physics.units
  * Added L, dL, cL and mL as synonyms to l, dl, cl and ml. ([#22741](https://github.com/sympy/sympy/pull/22741) by [@rikardn](https://github.com/rikardn))

  * Fixed deprecation warning when pow exponent is malformed ([#22167](https://github.com/sympy/sympy/pull/22167) by [@blackyblack](https://github.com/blackyblack))

* physics.vector
  - Fix the rendering of some diagrams in the PDF documentation. ([#22468](https://github.com/sympy/sympy/pull/22468) by [@asmeurer](https://github.com/asmeurer))

* polys
  * Speed up `field_isomorphism()`. ([#22737](https://github.com/sympy/sympy/pull/22737) by [@jksuom](https://github.com/jksuom) and [@skieffer](https://github.com/skieffer))

  * Add support for conversions `ANP` --> `AlgebraicNumber`. ([#22646](https://github.com/sympy/sympy/pull/22646) by [@skieffer](https://github.com/skieffer))

  * Fixed related issues in `minimal_polynomial()` and `field_isomorphism()`. ([#22562](https://github.com/sympy/sympy/pull/22562) by [@skieffer](https://github.com/skieffer))

  * Fixed a bug in minpoly ([#22610](https://github.com/sympy/sympy/pull/22610) by [@Leowbattle](https://github.com/Leowbattle))

  * Fixed a bug in `minimal_polynomial()`. ([#22560](https://github.com/sympy/sympy/pull/22560) by [@skieffer](https://github.com/skieffer))

  * Add calculation of integral bases for number fields in `polys.numberfields.basis`. ([#22316](https://github.com/sympy/sympy/pull/22316) by [@skieffer](https://github.com/skieffer))

  * Add prime factorization in number fields in `polys.numberfields.primes`. ([#22316](https://github.com/sympy/sympy/pull/22316) by [@skieffer](https://github.com/skieffer))

  * Add other supporting functionality and classes. ([#22316](https://github.com/sympy/sympy/pull/22316) by [@skieffer](https://github.com/skieffer))

  * New functionality can be accessed through new methods in the existing `polys.domains.algebraicfield.AlgebraicField` class. ([#22316](https://github.com/sympy/sympy/pull/22316) by [@skieffer](https://github.com/skieffer))

  * The `poly` function and `as_poly` methods now return `None` instead of raising `GeneratorsNeeded` for constant expressions when no generators are given. ([#20773](https://github.com/sympy/sympy/pull/20773) by [@kc611](https://github.com/kc611) and [@oscarbenjamin](https://github.com/oscarbenjamin))

  * Hermite normal form ([#22233](https://github.com/sympy/sympy/pull/22233) by [@skieffer](https://github.com/skieffer))

  * Utilities for non-invertible matrices ([#22233](https://github.com/sympy/sympy/pull/22233) by [@skieffer](https://github.com/skieffer))

  * Additions to DomainMatrix: columnspace, rowspace, is_upper, is_lower, is_square, rank ([#22233](https://github.com/sympy/sympy/pull/22233) by [@skieffer](https://github.com/skieffer))

  * Supply setitem method in DDM class ([#22233](https://github.com/sympy/sympy/pull/22233) by [@skieffer](https://github.com/skieffer))

  * IntegerPowerable class: supports powering for classes that define `__mul__` ([#22233](https://github.com/sympy/sympy/pull/22233) by [@skieffer](https://github.com/skieffer))

  * Remove some expensive and redundant convert operations when calculating syzygies ([#22273](https://github.com/sympy/sympy/pull/22273) by [@isuruf](https://github.com/isuruf))

  * Faster root computation for two-term polynomials with large integer constant. ([#22243](https://github.com/sympy/sympy/pull/22243) by [@oscargus](https://github.com/oscargus))

  * The `sympy.polys.numberfields` module was refactored into a package with a number of submodules. ([#22234](https://github.com/sympy/sympy/pull/22234) by [@skieffer](https://github.com/skieffer))

  - nroots() now checks with extra precision by default for roots. ([#20737](https://github.com/sympy/sympy/pull/20737) by [@kc611](https://github.com/kc611))

  * Fixed issue with solving quartic polynomial with complex coefficients. ([#17482](https://github.com/sympy/sympy/pull/17482) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

  * Improved multiple root finding when roots are complicated expressions evaluating to zero. ([#17482](https://github.com/sympy/sympy/pull/17482) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

* printing
  * Less verbose LaTeX printing for `Idx` class ([#22906](https://github.com/sympy/sympy/pull/22906) by [@ThePauliPrinciple](https://github.com/ThePauliPrinciple))

  * LaTeX and pretty printing of `FourierSeries` with zero sequence do not hang. ([#22772](https://github.com/sympy/sympy/pull/22772) by [@oscargus](https://github.com/oscargus))

  * `MatrixSymbol` with ^ in name can be LaTeX-printed without errors. ([#22772](https://github.com/sympy/sympy/pull/22772) by [@oscargus](https://github.com/oscargus))

  * No superfluous parenthesis for `Adjoint` and `Transpose` in LaTeX and pretty. ([#22772](https://github.com/sympy/sympy/pull/22772) by [@oscargus](https://github.com/oscargus))

  * LaTeX printing for `PowerSet` and ordinals. ([#22705](https://github.com/sympy/sympy/pull/22705) by [@oscargus](https://github.com/oscargus))

  * `S.Catalan` is now printed as `G` in LaTeX and pretty printers. ([#22663](https://github.com/sympy/sympy/pull/22663) by [@oscargus](https://github.com/oscargus))

  * Improved LaTeX-printing of `DFT` and `IDFT`. ([#22663](https://github.com/sympy/sympy/pull/22663) by [@oscargus](https://github.com/oscargus))

  * Fixed `str`-printing of unevaluated multiplication of reciprocals. ([#22706](https://github.com/sympy/sympy/pull/22706) by [@oscargus](https://github.com/oscargus))

  * Dedicated LaTeX and pretty printing for `Covariance`, `Expectation`, `Probability` and `Variance`. ([#22661](https://github.com/sympy/sympy/pull/22661) by [@oscargus](https://github.com/oscargus))

  * Support latex printing for `AlgebraicNumber` ([#22627](https://github.com/sympy/sympy/pull/22627) by [@skieffer](https://github.com/skieffer))

  * Meijer-G function and Bessel functions in MpmathPrinter ([#22506](https://github.com/sympy/sympy/pull/22506) by [@scimax](https://github.com/scimax))

  * More automatic code rewrites to use available functions. ([#22332](https://github.com/sympy/sympy/pull/22332) by [@oscargus](https://github.com/oscargus))

  * Automatic code rewrite support for the Rust printer. ([#22332](https://github.com/sympy/sympy/pull/22332) by [@oscargus](https://github.com/oscargus))

  * More Maple functions supported. ([#22381](https://github.com/sympy/sympy/pull/22381) by [@oscargus](https://github.com/oscargus))

  * Better support for Boolean functions (`Xor`, `Implies`, etc) in code generation through rewriting. ([#22311](https://github.com/sympy/sympy/pull/22311) by [@oscargus](https://github.com/oscargus))

  - Fixed issue with printing latex of unevaluated `Mul` with fractions ([#21101](https://github.com/sympy/sympy/pull/21101) by [@iam-abbas](https://github.com/iam-abbas))

  * Fixed LaTeX printing of `ZeroMatrix` and `OneMatrix` ([#22116](https://github.com/sympy/sympy/pull/22116) by [@oscargus](https://github.com/oscargus))

  * Better LaTeX printing of symbolic `Range`. ([#22088](https://github.com/sympy/sympy/pull/22088) by [@oscargus](https://github.com/oscargus))

  * Corrected C-printing of `Mod` (for negative divisors) ([#22089](https://github.com/sympy/sympy/pull/22089) by [@oscargus](https://github.com/oscargus))

  * Added js-printing of `Mod` ([#22089](https://github.com/sympy/sympy/pull/22089) by [@oscargus](https://github.com/oscargus))

  * Improved and corrected LaTeX-printing of `Mod`. ([#22091](https://github.com/sympy/sympy/pull/22091) by [@oscargus](https://github.com/oscargus))

  * Remove curly braces from subscripted variables in python() and pycode() ([#20806](https://github.com/sympy/sympy/pull/20806) by [@AaronStiff](https://github.com/AaronStiff) and [@oscargus](https://github.com/oscargus))

  * Fixed a bug where `TheanoPrinter` fails to print Euler's number _e_ (`sympy.core.numbers.Exp1`) ([#20335](https://github.com/sympy/sympy/pull/20335) by [@craymichael](https://github.com/craymichael))

  * `preview`'s use of `pyglet` now works on Fedora Linux ([#20600](https://github.com/sympy/sympy/pull/20600) by [@jamesjer](https://github.com/jamesjer))

* series
  * Limit now converts `Float`'s in the expression to `Rational`s or exact SymPy numbers when possible ([#22213](https://github.com/sympy/sympy/pull/22213) by [@0sidharth](https://github.com/0sidharth))

  * Fixed a bug due to insufficient power simplification in limits ([#22182](https://github.com/sympy/sympy/pull/22182) by [@0sidharth](https://github.com/0sidharth))

  * fixed bug in Order.contains ([#22170](https://github.com/sympy/sympy/pull/22170) by [@praneethratna](https://github.com/praneethratna))

* sets
  * `Range` now has a working `is_empty` method for symbolic ranges. ([#22087](https://github.com/sympy/sympy/pull/22087) by [@oscargus](https://github.com/oscargus))

* simplify
  * CSE now treats matrix symbols and subelements as atomic in cse ([#22840](https://github.com/sympy/sympy/pull/22840) by [@peabody124](https://github.com/peabody124), [@smichr](https://github.com/smichr), and [@zouhairm](https://github.com/zouhairm))

  * the presence of UndefinedFunction no longer affects how expressions with gamma functions are simplified ([#22618](https://github.com/sympy/sympy/pull/22618) by [@smichr](https://github.com/smichr))

  * `powsimp` now recognizes any negated exponent that is an integer or that occurs on positive bases ([#22578](https://github.com/sympy/sympy/pull/22578) by [@smichr](https://github.com/smichr))

  - `signsimp` is used as an inexpensive first step to `cancel` ([#7708](https://github.com/sympy/sympy/pull/7708) by [@smichr](https://github.com/smichr))

  * `signsimp` will extract a minus sign from an Add more reliably when evaluate=False ([#22232](https://github.com/sympy/sympy/pull/22232) by [@oscargus](https://github.com/oscargus) and [@smichr](https://github.com/smichr))

  * Fixed issue with simplifying infinity plus rational imaginary. ([#22024](https://github.com/sympy/sympy/pull/22024) by [@oscargus](https://github.com/oscargus))

* solvers
  - Bernoulli differential equations are more often classified as such in `classify_ode` because of a fix to matching ([#22799](https://github.com/sympy/sympy/pull/22799) by [@smichr](https://github.com/smichr))

  * disabling lower-order solvers automatically disables higher order solvers: cubics=False automatically sets quartic and quintic to False, too ([#22642](https://github.com/sympy/sympy/pull/22642) by [@smichr](https://github.com/smichr))

  * Fixed a bug causing `solve` to raise `GeneratorsNeeded` when an equation such as `sqrt(2)` is included in a system. ([#20773](https://github.com/sympy/sympy/pull/20773) by [@kc611](https://github.com/kc611) and [@oscarbenjamin](https://github.com/oscarbenjamin))

  * Bug in `nonlinsolve` with `exp` leading to exception sorted out. ([#22423](https://github.com/sympy/sympy/pull/22423) by [@oscargus](https://github.com/oscargus))

  * use of `match` was removed to make solving more reliable ([#22097](https://github.com/sympy/sympy/pull/22097) by [@Maelstrom6](https://github.com/Maelstrom6) and [@smichr](https://github.com/smichr))

  * `solveset` correctly solves `arg` when the argument is complex. ([#21925](https://github.com/sympy/sympy/pull/21925) by [@oscargus](https://github.com/oscargus))

* tensor
  * Array expression submodule has now reached a stable state and has been added to the documentation. ([#22936](https://github.com/sympy/sympy/pull/22936) by [@Upabjojr](https://github.com/Upabjojr))

  - Change the signature of `ArraySymbol` from `ArraySymbol(name, *shape)` to `ArraySymbol(name, shape)`. ([#22324](https://github.com/sympy/sympy/pull/22324) by [@Upabjojr](https://github.com/Upabjojr))

* utilities
  * `multiset_derangements` has an optimized finishing routine ([#22904](https://github.com/sympy/sympy/pull/22904) by [@smichr](https://github.com/smichr))

  * corrected a special-case derangement of a multiset where a single repeated element multiplicity is 1 less than the non-repeated elements (like 'mmabc' or 'mmmabcd') ([#22904](https://github.com/sympy/sympy/pull/22904) by [@smichr](https://github.com/smichr))

  * `generate_derangements` formerly always emitted derangements from filtered permutations; now, when a multiset is involved, the much faster `multiset_derangements` is called and the ordering of derangments will be different than before. ([#22904](https://github.com/sympy/sympy/pull/22904) by [@smichr](https://github.com/smichr))

  * Basic lambdify support for 1-D and 2-D `NDimArray` ([#22740](https://github.com/sympy/sympy/pull/22740) by [@oscargus](https://github.com/oscargus))

  * Fixed issue with lambdify of a `Piecewise` with `ITE` conditions. ([#22740](https://github.com/sympy/sympy/pull/22740) by [@oscargus](https://github.com/oscargus))

  * `language_level` is automatically set to 3 when compiling with cython using `utilities._compilation`, but can be overridden by providing another language_level. ([#22742](https://github.com/sympy/sympy/pull/22742) by [@oscargus](https://github.com/oscargus) and [@sympy](https://github.com/sympy))

  * iterables function for generating derangements of a sequence was added ([#21903](https://github.com/sympy/sympy/pull/21903) by [@rathmann](https://github.com/rathmann) and [@smichr](https://github.com/smichr))

  * `postorder_traversal` is moved from `utilities.iterables` to `core.traversal`. ([#22323](https://github.com/sympy/sympy/pull/22323) by [@oscargus](https://github.com/oscargus))

  * `interactive_traversal` is moved from `utilities.iterables` to `interactive.traversal`. ([#22323](https://github.com/sympy/sympy/pull/22323) by [@oscargus](https://github.com/oscargus))

  * Fixed issue with incorrect lamdifying behaviour of `Mod` when `modules = []`. ([#22080](https://github.com/sympy/sympy/pull/22080) by [@bjodah](https://github.com/bjodah))

* vector
  * Improved `srepr` for `BaseVector` and `BaseDyadic`. ([#22663](https://github.com/sympy/sympy/pull/22663) by [@oscargus](https://github.com/oscargus))

  - Always return `Derivative` instance from `_diff_conditional` in `operators.py` since the `coeffs` may be functions of the base scalars even if `expr` is not ([#20047](https://github.com/sympy/sympy/pull/20047) by [@lindsayad](https://github.com/lindsayad) and [@smichr](https://github.com/smichr))

* other
  * SymPy is now [PEP 561](https://www.python.org/dev/peps/pep-0561) compatible ([#22337](https://github.com/sympy/sympy/pull/22337) by [@ComPWA](https://github.com/ComPWA) and [@redeboer](https://github.com/redeboer))

  - Add a documentation guide listing SymPy's optional dependencies. ([#22693](https://github.com/sympy/sympy/pull/22693) by [@asmeurer](https://github.com/asmeurer))

  * Visitors to the documentation site, docs.sympy.org, using screen readers should have the text announced in the correct language. ([#22812](https://github.com/sympy/sympy/pull/22812) by [@bertiewooster](https://github.com/bertiewooster))

  * bare Relational (x == 1) and binary operations (x + 1) will raise a code-quality error if they are in the test suite and not in a `with-block` ([#22485](https://github.com/sympy/sympy/pull/22485) by [@smichr](https://github.com/smichr))

  * Use MathJax version 3 in the docs ([#22467](https://github.com/sympy/sympy/pull/22467) by [@asmeurer](https://github.com/asmeurer))

  * manual file-hander pitfall was removed ([#22410](https://github.com/sympy/sympy/pull/22410) by [@NaelsonDouglas](https://github.com/NaelsonDouglas) and [@python-pitfalls](https://github.com/python-pitfalls))

  * Type hints were added to silence all mypy errors in the sympy codebase. ([#22212](https://github.com/sympy/sympy/pull/22212) by [@oscarbenjamin](https://github.com/oscarbenjamin))

## Authors

The following people contributed at least one patch to this release (names are
given in alphabetical order by last name). A total of 68 people
contributed to this release. People with a * by their names contributed a
patch for the first time for this release; 33 people contributed
for the first time for this release.

Thanks to everyone who contributed to this release!
- Wang Ran (汪然)*
- Advait*
- AkuBrain*
- alijosephine*
- anutosh491*
- Leo Battle*
- Oscar Benjamin
- Anurag Bhat*
- Ayush Bisht
- Remco de Boer
- Francesco Bonazzi
- Zach Carmichael
- Kaustubh Chaudhari
- James Cotton
- Björn Dahlgren
- Nikhil Date*
- Risiraj Dey*
- Travis Ens*
- Isuru Fernando
- Tom Fryers*
- Matthias Geier
- Naman Gera
- Pieter Gijsbers*
- Oscar Gustafsson
- Sayandip Halder
- S. Hanko*
- Jerry James
- Kuldeep Borkar Jr*
- Evgenia Karunus*
- Steve Kieffer*
- Andreas Klöckner
- Matthias Köppe
- Ayush Kumar
- lastcodestanding*
- S.Y. Lee
- Andrey Lekar*
- Alex Lindsay
- Qijia Liu
- Hampus Malmberg*
- Anibal M. Medina-Mardones*
- Aaron Meurer
- mohajain*
- Abbas Mohammed*
- Jeremy Monat*
- Jason Moore
- Sidharth Mundhra
- naelsondouglas*
- Joannah Nanjekye
- Rikard Nordgren
- Chris du Plessis
- Mamidi Ratna Praneeth
- rathmann
- Hanspeter Schmid
- scimax*
- shubhayu09*
- Sudeep Sidhu
- Gagandeep Singh
- Gurpartap Singh*
- Chris Smith
- Paul Spiering*
- Aaron Stiff
- Kalevi Suominen
- Dennis Sweeney*
- Diane Tchuindjo*
- Aman Thakur*
- Eric Wieser
- Zouhair*
- zzj*

## SHA hashes

6cf85a5cfe8fff69553e745b05128de6fc8de8f291965c63871c79701dc6efc9	sympy-1.10.tar.gz
2009368e862cd29f1b568dc6572786371a2faa1cd8eb4d313e11a90195d6ee36	sympy-1.10-py3-none-any.whl
362fb7ff7437a8ac156147395c89487c156ba57ba406655a6fddace30c4b0fc6	sympy-docs-html-1.10.zip
de6a8445dbf0bf8f094495b18ccc49e1800d598adc40e194962ebe8792401164	sympy-docs-pdf-1.10.pdf