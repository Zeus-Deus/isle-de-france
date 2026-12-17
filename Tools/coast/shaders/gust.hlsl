float2 xy=P.xy*.01;
float phase=dot(float2(-.83,.56),xy)+TimeSec*1.65;
float slow=.49+.27*sin(.32*xy.y+.9*TimeSec)+.16*sin(xy.x*.18-TimeSec*.43);
float flutter=sin(phase)+sin(.52*phase+.54*xy.x)*.58+sin(xy.x*1.81+xy.y*2.6+TimeSec*4.76)*.23;
return float3(.89*flutter,-.61*flutter+.28*sin(phase*1.73),.16*sin(phase*2.4))*slow*Windage*Flex;
