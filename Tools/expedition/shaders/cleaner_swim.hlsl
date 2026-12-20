// Stroke in cycles (0 = wave origin); Effort in [0,1] (0 = quiet scull).
// Local displacement in cm. Leave the mouth and eyes rigid at all phases.
float beat = 6.28318530718*frac(Stroke);
float drive = saturate(Effort);
float q = saturate((Rig.x-.30)/.70);
float pulse = sin(beat-2.85*q);
float reach = abs(Rig.y);
float fan = (reach>=1. && reach<=2.) ? (reach-1.)*(.11+.09*drive) : 0.;
float3 offset = float3(.16*drive*q*q*q*pulse*pulse,
                      (.26+.74*drive)*q*q*pulse+sign(Rig.y)*fan*sin(beat+.71),
                      .54*fan*cos(beat+.71));
return mul(offset,GetLocalToWorld3x3(Parameters));
