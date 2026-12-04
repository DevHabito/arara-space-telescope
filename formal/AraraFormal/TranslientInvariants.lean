import Lean

/-!
# Exact-arithmetic invariants for the Translient comparator

At a Fourier mode, the upstream cross-convolved difference is
P_R * N - P_N * R. The projected motion response is linear in this
difference with fixed PSFs and noise; its two-coordinate power is quadratic.
We use integer real/imaginary coordinates to check the algebra exactly.
This is not an FFT implementation, a proof of floating-point equivalence,
a statistical calibration theorem, or observational validation.
-/
namespace AraraFormal.Translient

abbrev Mode := Int × Int

def cadd (a b : Mode) : Mode := (a.1 + b.1, a.2 + b.2)
def csub (a b : Mode) : Mode := (a.1 - b.1, a.2 - b.2)
def cneg (a : Mode) : Mode := (-a.1, -a.2)
def cmul (a b : Mode) : Mode :=
  (a.1 * b.1 - a.2 * b.2, a.1 * b.2 + a.2 * b.1)

def crossDifference (pR pN r n : Mode) : Mode :=
  csub (cmul pR n) (cmul pN r)

theorem crossDifference_swap (pR pN r n : Mode) :
    crossDifference pN pR n r = cneg (crossDifference pR pN r n) := by
  apply Prod.ext <;> simp [crossDifference, csub, cneg] <;> omega

theorem shared_convolved_sky_cancels (pR pN r n sky : Mode) :
    crossDifference pR pN (cadd r (cmul pR sky)) (cadd n (cmul pN sky)) =
      crossDifference pR pN r n := by
  apply Prod.ext <;> simp [crossDifference, cmul, csub, cadd] <;> grind

theorem equal_psf_factors (p r n : Mode) :
    crossDifference p p r n = cmul p (csub n r) := by
  apply Prod.ext <;> simp [crossDifference, cmul, csub] <;> grind

def cconj (a : Mode) : Mode := (a.1, -a.2)

def upstreamNumerator (pR pN r n : Mode) : Mode :=
  cmul (crossDifference pR pN r n) (cconj (cmul pR pN))

theorem upstream_numerator_swap (pR pN r n : Mode) :
    upstreamNumerator pN pR n r = cneg (upstreamNumerator pR pN r n) := by
  apply Prod.ext <;>
    simp [upstreamNumerator, crossDifference, cmul, csub, cconj, cneg] <;> grind

def motionProjection (weightsX weightsY delta : Mode) : Mode :=
  (weightsX.1 * delta.1 + weightsX.2 * delta.2,
   weightsY.1 * delta.1 + weightsY.2 * delta.2)

def power (v : Mode) : Int := v.1 * v.1 + v.2 * v.2

theorem project_neg (weightsX weightsY delta : Mode) :
    motionProjection weightsX weightsY (cneg delta) =
      cneg (motionProjection weightsX weightsY delta) := by
  apply Prod.ext <;> simp [motionProjection, cneg] <;> grind

theorem power_neg (delta : Mode) : power (cneg delta) = power delta := by
  simp [power, cneg]
  grind

def upstreamDenominator
    (pR pN : Mode) (noiseVarR noiseVarN epsilon : Int) : Int :=
  noiseVarN * power pR + noiseVarR * power pN + epsilon

theorem upstream_denominator_swap
    (pR pN : Mode) (noiseVarR noiseVarN epsilon : Int) :
    upstreamDenominator pN pR noiseVarN noiseVarR epsilon =
      upstreamDenominator pR pN noiseVarR noiseVarN epsilon := by
  simp [upstreamDenominator, Int.add_comm (noiseVarR * power pN)]

theorem projected_motion_power_swap (weightsX weightsY pR pN r n : Mode) :
    power (motionProjection weightsX weightsY (crossDifference pN pR n r)) =
      power (motionProjection weightsX weightsY (crossDifference pR pN r n)) := by
  rw [crossDifference_swap, project_neg, power_neg]

def separateFlags (flux motion fluxThreshold motionThreshold : Int) : Bool × Bool :=
  (decide (flux > fluxThreshold), decide (motion > motionThreshold))

theorem flux_flag_independent_of_motion (flux motionA motionB fluxThreshold motionThreshold : Int) :
    (separateFlags flux motionA fluxThreshold motionThreshold).1 =
      (separateFlags flux motionB fluxThreshold motionThreshold).1 := rfl

theorem mixed_case_keeps_both_flags
    (flux motion fluxThreshold motionThreshold : Int)
    (hf : flux > fluxThreshold) (hm : motion > motionThreshold) :
    separateFlags flux motion fluxThreshold motionThreshold = (true, true) := by
  simp [separateFlags, hf, hm]

#print axioms shared_convolved_sky_cancels
#print axioms equal_psf_factors
#print axioms upstream_numerator_swap
#print axioms upstream_denominator_swap
#print axioms projected_motion_power_swap
#print axioms mixed_case_keeps_both_flags

end AraraFormal.Translient
