float3 p = Parameters.PositionPrimitiveSpace;
float3 q = p-hinge;
q.xz = q.xz*wy.x+float2(-q.z,q.x)*wy.y;
q.xy = q.xy*az.x+float2(-q.y,q.x)*az.y;
q.yz = q.yz*wx.x+float2(-q.z,q.y)*wx.y;
q += hinge-pivot;
q.yz = q.yz*ax.x+float2(-q.z,q.y)*ax.y;
return mul(q+pivot-p,GetLocalToWorld3x3(Parameters));
