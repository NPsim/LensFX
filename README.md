# LensFX

LensFX is an avatar asset that provides a real-time renderer that takes over your in-game VRChat camera to apply post processing effects that Unity does not provide.

Every world offers their own post processing if any at all, so by default some worlds are better than others for taking photos. What if there was a way to standardize this so you can artistically shoot photos in every world regardless of what color grading and effects it provides, baked in or not.

LensFX uses a dedicated avatar light to generate a depth buffer from your camera's position so that screen-space shaders can be applied to your camera's real-time capture. This means that technically any screen-space shader algorithm can be applied such as those that are newer than what Unity provides, such as **Ray-Marched and Ground Truth Ambient Occlusion and Stochastic Screen-space Reflections**. 

With the addition of the depth buffer, **true bokeh blurring** can be applied in real-time compared to the default VRC camera's gated bokeh blurring engine -> there is a maximum level of blur that cannot be exceeded with the default camera. This also allows for 3D geometric bokeh elements such as the **explosive bokeh** inspired by cine effects and reverse-element lenses.

Apply basic color-picked white balancing to re-balance your shot's **temperature and tint**, or utilize a sampled white balancing that projects a 6500K light on your subject to actively test for the correct white balance if your subject normally leans to a certain color (typical with VRC avatars compared to humans).

Inspired by Adobe Lightroom, real-time edit your shot in the form of applying your basic **shadows, highlights, blacks, and whites** adjustments as well as providing advanced tone modifications such as **vibrance** and **dehaze** adjustments.

Inspired by Calibrite's photography on-site calibrator passport, **neutralize any baked in world color grading** to return to a near-blank canvas and apply your own stylistic choices. (This feature may be unreliable in worlds with extreme amounts of color grading)

Inspired by wildlife and event photography workflows, utilize **precapture** to reverse time and achieve perfect timing on shots that are hard to react to.

\+ a lot of other features that I'm too lazy to write about. Check the gallery folder if I ever add one to the repo.

## AI Disclosure
This project was AI pair programmed in approximately 1 month between me and Claude Opus 5.5/5.6 as a deep dive into AI coworked development.  

#### AI was used to:
 - Implement published technical papers
 - Implement bugfixes proceeding human RCA
 - Navigate the Unity ecosystem (I have essentially zero Unity-specific development experience)
 - Perform investigative reverse engineering of human supplied datasets
 - Build and perform preliminary test cases (outside of usability and integration test with external applications - VRChat, SteamVR)
 - Perform refactoring and honing of human-written proof of concept algorithms.
 - Automatically cover edge cases
 
#### AI was not used to:
- Establish architectures
- Set feature constraints
- Gather datasets for statistical analyses 
- Determine artistic choices (UI, preset creation)
- Determine real-world workflows for image post processing (I do photography irl)

#### Outcome of this project's deep dive into AI:
AI is a very powerful productivity multiplier, and I specifically choose the word "multiplier" versus "booster" because the term booster implies that there could be 0 productivity that existed in the first place whereas multiplier explicitly requires some fundamental understanding to exist.  

I come from the background of an industrial automation engineer with a CS degree (prior to the AI era) and adept experience in creating mods for Minecraft, TF2, and Payday but nothing in Unity, and I've only really touched VRC for about 3 months at the time of writing.  

For this entire project, AI was the translational layer between my understanding of what is possible with how to implement something within Unity. I draw extreme amounts of parallelism between the impacts of when Google Translate was first released and how AI shaped this project in both overall understanding and capabilities.

## Requirements:
 - This unity asset adds +1 invisible light to your avatar causing it to immediately become Very Poor. (The light is required to calculate ambient occlusion and others but mostly AO)
 - Python 3.11 or newer (3.15 is newest, get it from https://www.python.org/downloads/)
 - Python libraries that prompt to auto install on first boot if you don't have them. (Used to talk to VRChat and SteamVR for quick zoom/exposure binds to your controllers)

## Install:
1. MAKE A BACKUP OF YOUR AVATAR
2. Import the unity package to your unity
3. Wait for it to import the assets (this may take a minute or 2)
3. Right click your avatar root to bring up the menu
4. Look for LensFX -> Install on this Avatar
5. Wait for it to place the assets on your avatar (modifies your FX controller)
6. A long dialog should pop up saying what it installed.
7. Should be ready for publish/upload

## Using it ingame (first boot):
1. Open LensFX Controller.pyw
2. A prompt will appear asking to install packages (if it doesn't then you already have them installed)
3. At the top click VR Mode to switch to the pinnable VR monitor
4. Move it to a monitor you want it to use and make it full screen under the 3 lines menu.
5. Go in SteamVR and pin the monitor to your hand
6. To use: open steamvr and just laser mouse on the app to use it.

## Boot straight to VR mode:
LensFX VR Mode.pyw is placed in the same directory on first launch. Just open that instead of LensFX Controller.pyw to skip the full app and go straight to VR mode.

## Presets:
I've made some presets, they're located at the top right in VR mode.
To make your own, you have to use the full app and save them (gives you full control over all parameters).

## Usage by Radial menu:
Yeah this thing REALLY sucks, just use the pinnable VR monitor.

## Tips:
- Trigger+drag the row buttons to quickly adjust their sliders.
 - Enable Keep AF Zone After Timeout under Auto Focus, it's very handy
 - I added a bunch of desktop mode hotkeys to actually make it easier to take photos on desktop compared to in VR lol
 - The radial menu will show you what avatar your LensFX build currently uses.
 - If using face/eye tracking or other OSC apps, try making sure "Use port 9001" is unchecked.

## Reasons why to use the full app (what else can it do outside of VR mode):
 - Ability to undo baked in world colorgrading.
 - Add backdrop images (memes and GTA backgrounds)
 - Adjust shadows, highlights, blacks, whites
 - Tilt shift effects
 - Choose other AO algorithms (2007 Crysis 3 AO, Unreal 5's Fortnite AO, etc)
 - Check the renderer's performance hit on your GPU (yes, things are properly put through rendering algorithms on your GPU similar to antialiasing)
 - Take HDR photos that automatically format to DNG raw photos for editing in Adobe Lightroom or Adobe Camera Raw or Adobe Photoshop
 - Precapture for wildlife or event photography (up to 30 fps at 1s, resolution is based off your Spout Stream resolution)