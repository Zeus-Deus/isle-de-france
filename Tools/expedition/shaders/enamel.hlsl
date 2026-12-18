// Printed strokes and the enamel on the two pointers only. Constant
// radiance over one survey; the eye adapts, not the paint or the backdrop.
float charge=clamp(-Finish.y,0.,.45);
float3 pigment=Tone.rgb*float3(.74,1.,.86);
return 18.*charge*pigment;
