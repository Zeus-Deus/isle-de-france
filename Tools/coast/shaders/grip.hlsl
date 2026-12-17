// Deform the actual hanging mesh in the arm's local frame (centimetres).
// Flexion begins below the rolled cuff. Every digit shares a smooth field
// with its nail bed. Left and right have different, unhurried rhythms.
if(Station.x<4.5 || Station.x>6.5) return float3(0.,0.,0.);
float3 seat=Parameters.PositionPrimitiveSpace;
float3x3 rotation=GetLocalToWorld3x3(Parameters);
float handed=sign(determinant(rotation));
float3 cycle=float3(.933,1.412,.624);
float2 limits=float2(.035,.116);
float wave=sin(cycle.x*Seconds+.93*handed)+.39*sin(cycle.y*Seconds-.53*handed);
float curl=limits.y*(.64*sin(cycle.z*Seconds+.74*handed)+.36*wave);
// Bend toward the palm and relax. Roll the little finger farther than
// the index; the free thumb turns on the outside of its own shorter arc.
float ring=smoothstep(10.,16.,seat.x);
float thumb=smoothstep(15.,17.65,seat.x)*(1.-smoothstep(60.7,64.9,-seat.z));
float activeGrip=smoothstep(58.1,63.4,-seat.z)*lerp(1.11,.79,ring)*(1.-.93*thumb);
float pivotD=-60.8;
float2 delta=seat.yz-float2(0.,pivotD);
float flexD=-(curl+.026)*activeGrip;
float sD=sin(flexD),cD=cos(flexD);
float3 free=seat;
free.yz+=float2((cD-1.)*delta.x-sD*delta.y,sD*delta.x+(cD-1.)*delta.y);
free.y+=.11*thumb*wave;
float pivotW=-52.;
float2 heel=free.yz-float2(0.,pivotW);
float flexW=-limits.x*wave*smoothstep(47.8,55.7,-seat.z);
float sW=sin(flexW),cW=cos(flexW);
free.yz+=float2((cW-1.)*heel.x-sW*heel.y,sW*heel.x+(cW-1.)*heel.y);
return mul(free-seat,rotation);
