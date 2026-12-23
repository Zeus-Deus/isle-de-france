// Beads thrown out of a landing, in world centimetres. Each keeps its own
// clock and takes a new line every time. A spent one waits inside the stone.
float live=step(.0001,Film.x);
float span=.17+.16*frac(Film.x*7.31);
float turn=Clock/span+Film.x*13.7;
float3 dice=frac(sin((Film.x+floor(turn)*.0173)*float3(127.1,311.7,74.7))*4375.85);
float age=frac(turn)*span;
float way=6.2831853*dice.x;
float out1=10.+34.*dice.y;
float up=(38.+40.*dice.z)*age-490.5*age*age;
return live*float3(cos(way)*out1*age,sin(way)*out1*age,max(-1.3,up));
