// UV1.y is the signed tract id. All pivots and open-wing positions in local cm.
int part = (int)round(abs(Rig.y));
float side = sign(Rig.y);
float head = part<=3 ? Rig.x : 0.;
float spread = part==7 ? Wing.x : 0.;
float swing = side*spread*Wing.y;
float bend = side*spread*Wing.z*smoothstep(3.,7.,abs(Chart.y));
float fan = part==6 ? Rig.x : 0.;
float twist = -Neck.y*head-Fan.x*fan;
float turn = Neck.x*head-side*.128*fan*Fan.y;
float crouch = -Neck.z*(part==5 ? 0. : part==4 ? Rig.x : 1.);
float2 az = float2(cos(turn),sin(turn));
float2 el = float2(cos(twist),sin(twist));
float2 ax = float2(cos(swing),sin(swing));
float2 tip = float2(cos(bend),sin(bend));
float2 bow = float2(cos(crouch),sin(crouch));
