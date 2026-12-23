# LEMURIA · expanded vision and build strategy

**Status:** working direction, 2026-12-20. This document expands the existing West Shore expedition without replacing its playable history. It is a design and engineering contract, not a claim that the future sections already exist.

## The new definition of completion

LEMURIA is complete when it feels like a coherent first-person world rather than a route with a spectacular endpoint:

1. A new player understands who they are, what Ada left behind, why Noémie needs their help, and what question the coast is asking before the first photograph.
2. The southwest coast is a believable place when the player is not looking at the objective: weather, light, water, birds, reef life, work, traces of people and changing conditions continue on their own clock.
3. The player can make meaningful choices about investigation, care, risk and trust. Exploration is not a sequence of locks with a single correct order.
4. The hidden civilization is a lived-in society with material logic, maintenance, food, water, work, memory, disagreement and ecological limits. Its mystery comes from evidence and consequence, not glowing symbols or invented claims about Mauritian heritage.
5. Every major promise is playable in the same camera: approach, look down, turn around, handle equipment, retreat, return later, and see the world respond.
6. The game survives a fresh-player test. A player with no developer vocabulary can reach a meaningful first choice, recover from a wrong choice, and form a question they want answered next.

The published West Shore expedition remains the visual and physical benchmark. It is the prologue, not throwaway content.

## Creative north star

> A field investigator returns to the coast to reconstruct a missing photographic frame. The investigation discovers not a lost fantasy kingdom but an inhabited system whose water infrastructure, ecology and political memory have been mistaken for a myth. The player must decide whether to expose, protect or repair the connection between the modern coast and the people below it.

The first act should feel quiet, personal and specific. Noémie is not a quest dispenser. Ada is not a mystery-box excuse. Lemuria is not a reward room. Each is a person or society with incompatible needs, partial knowledge and the ability to be wrong.

## Mauritius: research guardrails

Mauritius must be represented as a real place before it becomes a fictional one. Le Morne is a World Heritage cultural landscape associated with maroonage, resistance to slavery and oral memory; its significance extends beyond the mountain into the foothills and coast.[1] The game must not turn that history, a sacred landscape or a local community into a supernatural key, collectible set or invented prophecy.

The coast is not a generic tropical biome.

Official Mauritian environmental material describes a connected coastal system of beaches and dunes, rocky shores, wetlands, mangroves, seagrass, lagoons and fringing reefs.[2][3]

Marine protected areas regulate different uses and protect habitats including seagrass, mangrove and coral systems.[2]

The NPCS is responsible for native terrestrial biodiversity and ecosystems, working with conservation partners on species recovery and park management.[4]

**Build rules:**

- Use real geography, ecology, language, architecture and history as research inputs, never as a costume.
- Label the fictional research company, survey route and hidden civilization as fiction.
- Never use a real traumatic site as a puzzle lock or imply that a real community preserved the fictional civilization.
- Let local people be contemporary agents with different jobs, opinions and boundaries, not a mystical chorus.
- Put cultural consultation and rights review before public use of oral histories, music, names, sacred practices or identifiable living people.
- Study references for scale, light, material, movement and habitat. Do not redistribute restricted reference images or build a skybox from aerial imagery.

## The player-facing first act

### Arrival: a human reason to stay

The opening five minutes should communicate through objects, not a lore wall:

1. The player arrives with Ada's damaged camera case and a field packet from Noémie.
2. A short physical note establishes the assignment: repeat two exposures before the archive closes; the disputed frame is marked *flare*.
3. A contemporary trace makes Noémie present without requiring a disembodied voice: a fresh tide note, a thermos still warm, a replacement battery and a handwritten correction to Ada's map.
4. The first free walk offers three readable directions: the camera on the shore, the inland webbing and the launch beyond the trees. None is a locked quest path.
5. The first photograph answers one question and creates two more. The second bearing proves the discrepancy is physical. The player chooses when to leave the shore.

The field packet remains the tactile memory system. Future dialogue should be delivered through proximity, radio/voice when justified, physical notes and companion presence—not a persistent HUD objective.

### Noémie: companion, not narrator

Noémie begins as a remote collaborator and becomes a conditional companion when the player earns trust. Her behavior must be systemic:

- She notices whether the player reads the packet, rushes the first camera, returns to inspect a changed tide mark, or ignores a safe route.
- She offers observations, not solutions. If she is uncertain, the uncertainty is preserved.
- She can disagree with Ada's interpretation and with the player's decision to open or protect a route.
- She remembers discoveries and omissions. Her later practical help depends on what the player actually documented, not on reaching a hidden trigger.
- She can leave the player alone. Silence is a valid state, not a broken dialogue queue.
- Her relationship has no morality bar. Trust is expressed through access, candor, willingness to risk herself and what she refuses to share.

The first implementation should be a data-driven conversation/relationship state, not a fake walking NPC. Build the companion's logic and interruption rules before adding a photorealistic face or body that would become a hardcoded showcase.

## The living coast

The coast is simulated at two resolutions:

- **Near field:** real articulated actors, contacts, footprints, wetness, wind response, sound emitters and interaction affordances.
- **Far field:** compact schedules and population state. Agents continue moving, feeding, resting, sheltering and reacting while outside the camera; they materialize only when the player can observe them.

Use the existing visitor model as the first proof. Fish already separate around a diver and boat, preserve territories and give the turtle right of way. Extend that principle to:

- dawn/dusk bird activity and roosting rather than random ambient loops;
- shore crabs, skinks, geckos and fruit bats with shelter and feeding territories;
- reef cleaning, grazing and schooling niches rather than a single “wildlife” population;
- tide, wind and rainfall changing access, visibility, footprints, sediment and sound;
- human traces that age: a moved line, a repaired mooring, a boat absent from its usual berth, fresh footprints crossing old ones.

The simulation must be deterministic enough to save a compact world state and cheap enough to run when the player is in the tide court. MassEntity and StateTree are candidates for large-scale agents and behavior; Epic's City Sample documents those systems for data-oriented agents and state-driven behavior, but the project should adopt them only after a disposable prototype proves they integrate with the current pawn, stream budget and save model.[5]

## Lemuria: civilization design

Lemuria is an immense civilization revealed in layers. The first rooms are not a city tour; they are infrastructure at work.

### Material language

Retain the existing evidence: paired pressure races, ceramic replaceable cheeks, overflow lines, worn handholds, scratched gauges, silt shadows and mismatched repairs. Expand it into a consistent grammar:

- **Water:** every district has intake, filtration, storage, overflow, brine management and maintenance access.
- **Food:** gardens, algae beds, shellfish terraces and preserved stores explain what people eat and who tends it.
- **Work:** wear patterns, tool marks, delivery paths and abandoned repairs reveal labor before characters explain it.
- **Architecture:** public, domestic, industrial and sacred spaces differ in scale, acoustics, privacy and repair quality.
- **Light:** bioluminescence is ecological or technological and has a cost. No decorative magic glow.
- **Writing:** use a material notation system tied to measurement and access, not an invented translation puzzle that claims to represent a real culture.

### Social structure

The hidden population is not one faction. Start with three pressures:

1. **Keepers** maintain the water system and want the surface connection controlled.
2. **Drifters** live along the old channels and want access to food, work and movement restored.
3. **Witnesses** preserve memory of the last surface contact and disagree about whether Ada's camera is proof or danger.

These are working design categories, not final names. Each group needs ordinary people, conflicting motives, humor, fatigue, loss and practical competence. The player should be able to help one person without solving the whole society.

### Discovery regions

The city grows by ecological and infrastructural logic:

- **Dry garden:** the first consequence space. A reversible bypass can wet seed beds, drain a street or preserve the garden; the player sees the cost at hand scale.
- **Overflow elevation:** terraces, maintenance stairs and inhabited workshops reveal how many people depended on the water system.
- **Canal neighborhoods:** residents move between pressure-safe streets, markets and repair bays; access changes with the player's earlier water decision.
- **The listening basin:** a civic acoustic/measurement space where the receiver's pattern becomes a social argument.
- **The lower commons:** a large, inhabited district with food, trade, schooling, work and disagreement—not a monumental reveal only.
- **The threshold:** a choice about disclosure, repair or concealment that changes later routes and relationships.

The city is complete only when at least two destinations can be approached in different orders, when the same world state is visible from multiple distances, and when a return visit reveals changed life rather than a reset exhibit.

## Engineering architecture

Preserve the single `ABeachWalker` camera and input funnel. Add systems around it rather than creating a second player controller.

### World state

Extend the compact `FExpeditionState` owned by the expedition layer. The long-term scope includes:

- chapter and discovered regions;
- accepted observations and case state;
- companion relationship and pending conversation beats;
- water-system decisions and downstream consequences;
- world clock, weather seed and habitat schedules;
- visited/changed landmarks, with bounded event history.

The field file currently records two repeat photographs, arrival at Tide
Court, the last completed garden action and answers sent to Noémie. Older
books still open. A player who leaves the handles alone keeps the original
garden state. A player who has turned the lower handle twice comes back
to salt. Neither is a morality score. The first street records whom you met,
the fall you witnessed, the decision and whether the water has reached the
receiver. The shift can restart with that obligation, not a half-posed body or
a duplicated load. A shared world clock and district history are still ahead.

Keep transient pose, held input, camera alignment, pressure hand position and streaming state out of the save. Preserve unknown/newer save files exactly as the current logbook does.

### Content layers

- **C++ pure rules:** state transitions, preconditions, save schema, deterministic habitat schedules and semantic descriptions.
- **Unreal actors/components:** visible geometry, animation, audio emitters, interaction traces and material parameters.
- **Data assets:** dialogue beats, character facts, habitat schedules, region manifests, material families and consequence definitions.
- **Offline recipes:** authored meshes, terrain fields, collision, nav/clearance data and PCM; recipes never silently replace saved assets.
- **PlayRelay:** semantic observations/actions and refusal reasons; never a second simulation or hidden teleport path.

### Streaming and performance

Keep authored geometry and data partitioned by region. Begin with additive sublevels/Data Layers and a bounded asset manifest rather than migrating the whole map to World Partition before a use case exists. Near-field actors and animation are admitted only when visible or semantically relevant. Far-field state advances in a cheap deterministic model. The real browser gate remains rendered frames, controls, audio output, handback and clean shutdown separately.

## Beyond the receiver: The Dry Garden

The branch is beside the grate, not through it. The walk, handles and water states are in the game. The first two people beyond the beds have their own work and can disagree about a water share. Both rooms still need an unaided visual test.

**Player experience:**

1. The receiver response points to a dry maintenance branch, not a quest marker.
2. The player finds a garden/tool trace and a bypass with two physically distinct handles.
3. Completing the first turn admits a trickle. Taking a hand away early does not commit the action.
4. The player can close it again, drain part of the street, or continue and accept salt intrusion into the garden. There is also a longer way around, without touching either grip.
5. The choice changes the waterline, sound and footing. The next test is whether a returning player can tell whose work it changed, without opening a menu.
6. No choice deletes the route. Every reachable state has a reversible path or a clearly legible long-term consequence.

**Acceptance gates:**

- New-player test: the player can infer the first choice without a floating marker.
- Geometry: garden, street, bypass, handle and tool traces read at foot and hand scale.
- Interaction: both handles require approach, facing, hand contact and continuous motion.
- State: trickle, closed, drained and salt-intrusion states persist through restart. A partially turned grip does not.
- Return: the player can back out from every intermediate position without a camera cut.
- Audio: water flow and mechanism state differ; silence remains intentional during handback.
- Semantic: PlayRelay exposes the garden state and refuses handles from the wrong side.
- Visual: fresh-process native and browser captures preserve the West Shore grove, waterline, body, lighting and turn-back quality.

## Roadmap

### Phase A · onboarding and foundations

- Freeze the newcomer test and first-act beat sheet.
- Add `FExpeditionState` and versioned save migration tests.
- Add Noémie's relationship/conversation state without a visible NPC shortcut.
- Add semantic descriptions for chapter, companion context and unresolved questions.

### Phase B · dry garden

- Research and freeze a coherent reference pack for a basalt-water agricultural/maintenance space.
- Author one garden, one street, one bypass and one consequence set.
- Build the reversible interaction and real save/restart path.
- Playtest the same slice as a new player, a returning player and a PlayRelay spectator.

### Phase C · living coast

- Extend habitat schedules and weather/tide interactions from the existing visitor system.
- Add one contemporary Mauritian working character and one optional coastal activity, with consultation and rights review before public release.
- Measure near/far simulation cost under the existing stream budget.

### Phase D · first inhabited Lemuria district

- In the measuring street, Senn times a diversion and Neri binds the filters she can actually send. The water changes the work, not the other way round. The pressure rolls, eye contact and tools still need judgement in motion from the player's height.
- The night freight now takes the same loaded frame below the measuring street. A dry stair leads to the other end of the rope. Neither desk controls access. Judge both landings and the passage of the load at normal walking speed in the rendered game.
- Oren feels the rope through a post. His account of Ada conflicts with Neri's. A wash brought out to dry can change what you ask him and which account you go home with. Check that the gesture, not a prompt, explains why he can't always answer.
- The household can wait for its turn, receive a pair, or use a screen carried down the stairs. Carrying one means putting the lamp away. The story is available whichever choice you make.
- Beyond the wash: follow a batch of peel which didn't dry. Let the longer route take you somewhere as interesting as the shortcut. Give a printer a reason to read Ada's photograph one way and the family a different reason to turn it over. Nobody should require your services before they get on with their day.
- Carry the effects of water, heat and repair into the domestic street. Make a change legible at the beds, in the public record and at the far end of the supply. A district is not finished when its machines work.

### Phase E · the larger world

- Add connected districts, factions, optional expeditions, relationship consequences and a disclosure threshold.
- Revisit architecture only when a proven content/streaming limit demands it.
- Define the final game through player freedom and world response, not a checklist of landmarks.

## Evidence policy

Every milestone needs: a frozen source/reference manifest, a fresh-process native run, a real PlayRelay run, an unedited gameplay take, changing-scene screenshots, a novel return view, saved-state readback and separate performance/audio/shutdown receipts. A design document, a generated asset, a successful launcher check or a static screenshot is not acceptance by itself.

The current build still has known streaming cadence weaknesses in the offshore route. Those remain open and must not be hidden by expanding the map. New content is accepted only when it improves the player's experience without weakening the existing walk, return view, physical handling or performance gates.

## Sources

[1] https://whc.unesco.org/en/list/1259
[2] https://ode.govmu.org/protected-areas-marine
[3] https://ode.govmu.org/cmarine-biodiversity
[4] https://npcs.govmu.org/Pages/About%20Us/Overview.aspx
[5] https://dev.epicgames.com/documentation/unreal-engine/city-sample-project-unreal-engine-demonstration
