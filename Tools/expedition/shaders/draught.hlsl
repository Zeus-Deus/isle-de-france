// The air in the hall moves. Flames lean and stretch from the wick up, each on
// its own beat; the glass does not. Centimetres.
float up=saturate(Part.y)*step(.5,Part.x);
float t=Clock*1.+Beat*61.;
float slow=sin(t*1.31)+.6*sin(t*2.17+1.9);
float quick=sin(t*7.9)+.7*sin(t*12.7+.8);
float lean=up*up;
return float3(lean*(.16*slow+.045*quick),lean*(.13*sin(t*1.73+.7)+.04*sin(t*9.7)),up*(.20*sin(t*2.9+.4)+.09*quick));
