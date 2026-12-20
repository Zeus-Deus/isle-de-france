#pragma once
#include <cstdint>

namespace Lemuria
{
// One set of lines for the e-paper renderer, the player and the semantic port.
// A slot records a conversation, not the variant the player happened to see.
// Keep slots stable in saved files. Earlier answers select later variants.
struct FDispatch
{
    const char* Id;
    int Slot;
    const char *Incoming,*First,*Second,*AnswerA,*AnswerB;
};

inline constexpr FDispatch Dispatches[]={
    {"proof",0,"I found your red pencil in Ada's coat. She'd sharpened both ends. Can we talk about that print?","I marked it as flare.","Just the settings.","I know. Your sister paid for a second print. She kept it in her shoe so you wouldn't find it.","28 mm. Orange tripod by the water. Centre the reef between the short wires and let your hands settle."},
    {"counterfoil",1,"You said you marked it. Turn the slip over. The second set of initials is mine.","You agreed with me?","Did she call you?","I agreed with the easier answer. Try the high camera. Look for the patch the foam goes straight over.","Yes. All she wanted was the tide book. I told her to wait till morning. I still have it out on my desk."},
    {"waterline",1,"One frame in. Ada used to leave the lens cap on and swear at the light meter. Every single time.","I miss that.","Where's the climb?","Me too. I still put the cap in my pocket when I see a camera. I found three in the wash.","Turn your back to the sea. Walk through the orange ties. At the rock, face the loop before you clip on."},
    {"late",1,"You got the low shot before you called. Good. I was going to ask you not to come.","Why?","I'll do the ridge.","I gave Ada the spare key. I thought she was going for a jacket. The launch was already gone by then.","Look inland for the orange ties. Keep the low photograph. I want to put the two horizons side by side."},
    {"negative",2,"I pulled the log. She signed a second camera out to ME. If I send you the entry, whose name goes on it?","Both of ours.","Leave yours off.","Both, then. Case 26. There's a notch in the dial. She always lined it up with the gap in the breaking water.","No. My name was on the rejection. It stays on the correction. Look for case 26 on the launch."},
    {"bearing",2,"The sun moved. The cut stayed put. The archive wants a position with your print. What do I send?","The whole frame.","Crop out the bearing.","I'll send a full contact print. Her next roll is in case 26 on the launch. Check the dial inside.","I'll print it by hand. No edge marks. There's a second camera on the boat. Case 26. Keep that one off the sheet."},
    {"return",3,"You're back in range. For six minutes I could hear a pump through the spare line. Then it stopped.","I found a receiver.","Listen again.","Was it clamped to the pipe? I made Ada a bracket from our rain gauge. One corner filed down.","I am. Nothing. When I took the headphones off I was still counting. Could you hear it too?"},
    {"branch",4,"Your last trace has a second line under the first. It tails off, then comes back. What changed?","I opened a feed.","I need more time.","Please check where it ends. Ada once watered my entire kitchen from a tap two rooms away.","Take it. I've turned the sign on the door round. As far as the office knows I'm out to lunch."},
    {"street",5,"I've got your pressure strip. The return is almost flat now. Is there anybody at the other end?","Someone works here.","I can't be sure.","Then the next question is theirs to answer. I can hold the photographs till you ask them.","Neither can I. Watch for the difference between something that broke and something that got mended."},
    {"salt",6,"Whoever left that tool will come back for it. What do I put in the record about the salt?","Put my name on it.","Wait for me.","I will. And I'll put mine under it. A photograph of the damage isn't a repair. Find out what they need.","I can wait. The water won't. Find out what they were growing before you try to fix anything."},
    {"fold",7,"On the gate? Ada made me hold up that strip of tin while she put the screws back in.","It's loose.","Was that her last day?","She left a gap on purpose. Stand back a little. Watch what comes out behind the ant.","No. We went back to take it off. By then there was a gecko living under it, so we left it."},
    {"ant",8,"So quick, isn't it? I have half a roll of that plank. Only one frame with the gecko in it.","Can I see it?","Whose roll?","When you're back. The good bit's in the corner. Ada's sleeve. She was there the day they fixed the gate.","Mine. I was learning. Your sister made me keep the empty frames too. For the times on the edge."},
    {"pencil",8,"Told you. You used to bring me a pencil mark on a scrap of paper for every ant it caught.","You kept those?","I was counting misses.","Of course. All four of us signed the bottom of the last one. I wish I'd kept more ordinary things.","Oh. Then I owe your sister a very expensive lunch. She said the little ones missed half the time."},
    {"date",8,"I checked the date for you while you watched it hunt. We mended the gate on a Thursday.","That's the wrong tide.","You were with her.","Yes. The date on that roll is the day we printed it. We may have the order wrong.","Till the bus came. I can still see her putting her hand out to stop it. She changed her mind."},
    {"knock",9,"You're back. I put two mugs out and then realised what I'd done. Do you want me to put the kettle on?","Someone knew Ada.","Keep her mug out.","How did they know which of us was coming? Ada took a picture of us working in the darkroom. I never saw a print.","I will. There's a boot print on the counter. I used to tell her off for sitting up here."},
    {"names",9,"A parcel from Ada. Postmarked the day she left. There's a piece of white china tied to the string.","I signed with Senn.","Show me the back.","Senn. That's on the china. Ada put names on the back of every portrait. Ask Senn if I can open the parcel.","A little ladder scratched into it. Three rungs and a wheel. Ada used to draw a wheel on freight she hadn't paid for."},
    {"seal",9,"Still nothing from you since the shore. I'm packing up the trays. Tell me what you need me to keep.","Leave the names off.","The wet negatives.","No names. You know Ada asked me the same thing? I said no. I thought it was the other way round, that she needed us to find her.","They're hanging over the sink. One's a group portrait. Nobody's looking at the camera. They're all looking down."},
    {"cuffs",10,"A crab under a curl of bark? We sat there till our cuffs were wet. Your sister had a shutter cable up her sleeve.","What was it for?","We used to sit here.","So she wouldn't shake the camera. I remember her squeezing it every time that little claw went up.","I know. When I sat on your side she made me move. She said she was keeping the light for you."},
    {"claw",11,"That little claw going up to its mouth. I know this frame. Let me check the sleeve.","Who else was there?","Take your time.","You were. In the photo before it you're laughing so hard Ada's got hold of your shirt.","There. A time for the high station. Same light, next afternoon. She drew a line between the two frame numbers."},
    {"cable",11,"You asked about the cable. There's a picture of us sitting by the crab hole. The release is lying loose on the sand.","Who took the picture?","And the next one?","You did. Oh, I'd forgotten. You set the timer. That's why she could sit down with us.","The high station. There's that hole in her cuff. I sewed it up for her. She put the cable right back through it."},
    {"hour",11,"You said you sat here together. I've just found a whole strip of that little claw coming up, over and over.","She was teaching me.","She hated waiting.","She printed the one where you missed it. On the back she wrote: my assistant. She crossed out assistant. Wrote partner.","She waited over an hour by the orange ties for the light to reach the rock. I thought she was waiting for you."}
};

inline constexpr int CallCount=sizeof(Dispatches)/sizeof(FDispatch);
inline constexpr int ReplySlots=7;
static_assert(CallCount*3<=64,"Field set atlas is full");

inline int Answer(uint32_t Memory,int Slot)
{
    return Slot>=0 && Slot<ReplySlots ? int((Memory>>(2*Slot))&3u) : 0;
}
}
