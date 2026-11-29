namespace AraraFormal.EventAttribution

/-- Exact integer units for a simplified pixel measurement.
    The gain acts on target flux. The offset is added after that gain. -/
def observe (footprint incidentFlux gain offset : Nat) : Nat :=
  footprint * (incidentFlux * gain) + offset

theorem fluxGainAmbiguity (footprint flux nominalGain attenuation offset : Nat) :
    observe footprint (flux * attenuation) nominalGain offset =
    observe footprint flux (attenuation * nominalGain) offset := by
  simp only [observe, Nat.mul_assoc]

def window {Pixel Cadence Telemetry : Type}
    (footprint : Pixel → Nat) (flux gain attenuation : Cadence → Nat)
    (offset : Pixel → Cadence → Nat) (telemetry : Telemetry)
    (astrophysical : Bool) : (Pixel → Cadence → Nat) × Telemetry :=
  (fun p t =>
    if astrophysical then
      observe (footprint p) (flux t * attenuation t) (gain t) (offset p t)
    else
      observe (footprint p) (flux t) (attenuation t * gain t) (offset p t),
   telemetry)

theorem identicalWindows {Pixel Cadence Telemetry : Type}
    (footprint : Pixel → Nat) (flux gain attenuation : Cadence → Nat)
    (offset : Pixel → Cadence → Nat) (telemetry : Telemetry) :
    window footprint flux gain attenuation offset telemetry true =
    window footprint flux gain attenuation offset telemetry false := by
  change (fun p t => observe (footprint p) (flux t * attenuation t) (gain t) (offset p t), telemetry) =
    (fun p t => observe (footprint p) (flux t) (attenuation t * gain t) (offset p t), telemetry)
  congr 1
  funext p t
  exact fluxGainAmbiguity (footprint p) (flux t) (gain t) (attenuation t) (offset p t)

theorem classifierCannotSeparate {Pixel Cadence Telemetry Output : Type}
    (classify : ((Pixel → Cadence → Nat) × Telemetry) → Output)
    (footprint : Pixel → Nat) (flux gain attenuation : Cadence → Nat)
    (offset : Pixel → Cadence → Nat) (telemetry : Telemetry) :
    classify (window footprint flux gain attenuation offset telemetry true) =
    classify (window footprint flux gain attenuation offset telemetry false) :=
  congrArg classify (identicalWindows footprint flux gain attenuation offset telemetry)

end AraraFormal.EventAttribution
