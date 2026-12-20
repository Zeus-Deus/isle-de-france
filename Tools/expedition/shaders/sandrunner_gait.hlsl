float3 p=Parameters.PositionPrimitiveSpace*10.;
float3 v=p-pivot;
float2 q=p.xz-hinge.xz;
v.xz+=q*(cos(blade)-1.)+float2(q.y,-q.x)*sin(blade);
float3 moved=v*cos(angle)+cross(axis,v)*sin(angle)+axis*dot(axis,v)*(1.-cos(angle));
return mul((moved+pivot+shift-p)*.1,GetLocalToWorld3x3(Parameters));
