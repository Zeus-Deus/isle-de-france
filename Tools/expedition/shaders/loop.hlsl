// World cm before displacement. The first six cm seat on the LP union;
// the far ferrule and the entire demand valve ride at the mouth.
float extension=length(Unbent-Swivel);
return SocketShift*(1.-smoothstep(6.,48.,extension));
