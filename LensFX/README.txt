LensFX - camera-only lens effects and letterbox for the VRChat handheld camera (PC)
==================================================================================
This package: Build 196 - 2027-01-01 - fa15c9

INSTALL
  1. Right-click your avatar in the Hierarchy > LensFX > Install on This Avatar
     (or select it and use Tools > LensFX > Install on Selected Avatar)
  2. Upload the avatar.
  Own pictures for the Backdrop: drop them in Assets/LensFX Backdrops before step 1. After
  adding or changing pictures, do both steps again.
  LensFX Controller, the desktop app (Windows): install Python 3.11 or newer from python.org, then
  double-click LensFX Controller.pyw. Its first start lists the free libraries it needs and what
  each one is for; one click installs them all, and the app starts by itself. OSC has to be on in
  VRChat (Action Menu > Options > OSC > Enabled).

IN GAME
  Open the VRChat camera, then Action Menu > LensFX - NN (NN = the installed build):
    Aspect Ratio
      32:9 Super Ultrawide, 2.39:1 CinemaScope, 2:1 Panoramic, 16:9 HD (Default),
      3:2 Full Frame, 4:3 Classic, 5:4 Medium Format, 1:1 Square
    Lens
      Distortion            0% pincushion . 50% none . 100% fisheye-strength barrel
                            (starts at 50% = off). The barrel side is a fisheye-style curve:
                            58% looks like the old maximum, 75% is strong, 100% is a
                            near-180-degree fisheye
      Mustache              0% / 100% wavy distortion . 50% none      (starts at 50%)
      Chromatic Aberration  0% none -> 100% strong fringing           (starts at 0% = off)
      Reset Distortion      puts Distortion and Mustache back to off
      Reset Chromatic Aberration  puts Chromatic Aberration back to off
      Focus & Bokeh         submenu (depth of field; see DEPTH OF FIELD NOTES):
        Depth of Field      on/off. Turn the VRChat camera's own Focus off first
        Autofocus           on: focus on whatever is under the AF point.
                            Off (default): use Focus Distance
        Focus Distance      manual focus, 0.1 m -> 100 m, log          (starts at 39% = 1.5 m)
        Aperture            f/0.25 -> f/32 in stops; smaller = more blur (starts at 50% = f/2.8)
                            (0% f/0.25, 14% f/0.5, 29% f/1, 36% f/1.4, 43% f/2, 57% f/4,
                            71% f/8, 86% f/16). Below f/1 = a bigger sensor's look
        AF Point            submenu: AF Point X (0% left -> 100% right), AF Point Y
                            (0% top -> 100% bottom); both start at 50% (centre).
                            Area Autofocus: focus on what fills a circle around the point
                            (with Autofocus on).
                            Area Radius: 1% -> 50% of the frame height, log (starts at 59% = 10%)
        Bokeh               submenu:
          Bokeh Shape       submenu: Round (Default), 4, 5, 6, 7, 8 or 9 Blades, and
                            More Shapes (Heart, Star, Donut (Mirror Lens), Paw Print, Fish)
          Shape Rotation    turns the shape (blades: one blade per 100%; others: a full turn).
                            4 Blades starts as a square
          Blade Roundness   0% straight-sided polygon -> 100% circle   (starts at 0%)
          Cat's Eye         bokeh squeezed toward the corners, 0% -> 160%
                            (dial 100% = 160%; starts at 0%)
          Oval              0% round -> 100% twice as tall as wide     (starts at 0%)
          Quality           submenu: Quality 1x -> 64x samples, log (17% = 2x, 67% = 16x;
                            starts at 0% = 1x), stops at 16x unless Extended Quality
                            (to 64x) is on. For photos: the preview's frame rate drops
          Reset Bokeh       all of the above back to their starting values
          Explosive Bokeh   submenu (floral bloom lens look):
            Explosive Bokeh   on/off (starts off)
            Stretch           how long the petals get toward the edges   (starts at 50%)
            Tip Sharpness     how pointed the outer end is; 0% = ovals    (starts at 50%)
            Tip Glow          how much brighter the tip is; 0% = even. Goes twice as far
                              as before: the app shows 0-200%, dial 100% = 200%
                              (starts at dial 25% = 50%)
            Reset Explosive   the three dials back to their starting values
        Show Focus          camera preview only: what's in focus turns green, and the AF
                            point gets a small square
        Tilt-Shift          submenu:
          Tilt-Shift        on/off: Focus Tilt and Shift only work while it's on;
                            off keeps their settings for next time     (starts off)
          Focus Tilt        0% flat (off) -> 100% = 88 degrees: leans the plane of sharp
                            focus around the focus point                (starts at 0%)
          Tilt Direction    which side leans away, a full turn: 0% top, 25% right,
                            50% bottom, 75% left                       (starts at 0%)
          Vertical Shift    -45 -> +45 degrees, 50% = none: how far the camera is tilted
                            up (down below 50%); vertical lines come out straight and
                            parallel, like a level camera with a shifted lens
          Horizontal Shift  the same sideways (how far the camera is turned right)
          Reset Tilt-Shift  all four back to their starting values
    Bloom & Flare
      Bloom                 on/off                                    (starts off)
      Intensity             0% none -> 100% strong glow               (starts at 20%)
      Threshold             lower = more of the image glows           (starts at 42%)
      Radius                size of the glow                          (starts at 26%)
      Reset Bloom           the three dials back to their starting values (keeps on/off)
      Anamorphic Flare      submenu:
        Anamorphic Flare    on/off: streaks across bright lights, like an anamorphic lens
        Intensity           brightness of the streaks. The dial is cubed, so the low end is
                            fine-grained: 22% = 1% brightness . 10% = 0.1% . 46% = 10% .
                            79% = 50% . 100% = full               (starts at 33% = 3.5% bright)
        Threshold           how bright a light must be to streak: 0% = 25% of white .
                            50% = white . 100% = 4x white, log scale      (starts at 100%)
        Length              how far streaks reach each side: 0% = 3% of the frame width .
                            100% = the whole width, log scale    (starts at 60% = 25% wide)
        Shape               submenu:
          Anamorphic Streak one line through each light (the default)
          4-Point Star      two crossed lines, like a cross-screen filter
          6-Point Star      three lines 60 deg apart, like a 6-blade aperture
          Angle             rotates the streak or star: 0% = -90 deg . 50% = level (one arm
                            horizontal) . 100% = +90 deg                  (starts at 50%)
          Falloff           how quickly streaks fade along their length: 0% = nearly even
                            out to Length . 50% = normal . 100% = bright core that fades
                            fast                                           (starts at 50%)
          Thickness         how wide the streaks are: 0% = thin (as the light makes them) .
                            100% = 3% of the frame height; squared, so the low end is fine.
                            Wider is softer; partly brightened so it doesn't fade away.
                            Above 0% it adds a small extra pass           (starts at 100%)
        Flare Color         submenu: Hue (0-100% = 0-360 deg, starts at 60% = 216 deg blue),
                            Color Strength (0% = white streaks, starts at 70%), and presets:
                            Classic Blue (Default), Cyan, Purple, Amber, Red, White
        Neutral Color       streaks take each light's own color instead of the Flare Color
                            (picking a Flare Color preset turns it off)     (starts off)
        Reset Flare         every flare dial back to its starting value (keeps on/off and
                            the Shape)
    Color
      Contrast              50% unchanged. Above 50% pushes tones away from mid gray (darker
                            shadows, brighter highlights); below flattens   (starts at 50%)
      Saturation            like Lightroom: 0% black & white, 50% unchanged, above 50%
                            makes every color stronger                     (starts at 50%)
      Dehaze                like Lightroom: 50% unchanged. Above 50% removes haze / fog (adds
                            depth and color to washed-out areas); below 50% adds haze
                                                                            (starts at 50%)
      Vibrance              like Lightroom: 50% unchanged. Above 50% boosts muted colors
                            most, vivid colors and reds least; below 50% takes the most
                            from muted colors                              (starts at 50%)
      Tone                  submenu, like Lightroom's Basic panel (50% = unchanged on each,
                            0% = -100, 100% = +100; all start at 50%):
        Highlights          below 50% recovers bright areas, above brightens them
        Shadows             above 50% opens up dark areas, below deepens them
        Whites              the white point: below 50% pulls slightly blown areas back,
                            above pushes the brightest parts toward clipping
        Blacks              the black point: below 50% crushes the darkest parts to black,
                            above lifts black toward gray
        Reset Tone          all four back to unchanged
      White Balance         submenu:
        Temperature         white balance like a camera's WB setting, in Kelvin:
                              0% = 2500 K . 50% = 6500 K (unchanged) . 100% = 12000 K
                            Lower = cooler / bluer (e.g. 3200 K tungsten), higher = warmer.
                            (starts at 50% = 6500 K)
        Tint                0% strong green (-300) . 50% none . 100% strong magenta (+300);
                            100 = 0.4 stops. (starts at 50% = none) In the app it's -300..+300;
                            the old range was -100..+100, so a Tint saved on the avatar before
                            this version comes back 3x as strong - set it again once
        Presets             3200 K Tungsten, 4000 K Fluorescent, 5600 K Daylight,
                            6500 K Neutral (Default), 7500 K Cloudy, 9000 K Shade
                            (each also sets Tint back to none)
      Auto Exposure         submenu:
        Auto Exposure       on/off: meters every frame before any effect   (starts off)
        Compensation        -4 -> +4 EV, 50% = none                    (starts at 50%)
        Smoothing           seconds to settle on a new reading, 0 -> 1 s; 0% = every
                            frame on its own                         (starts at 20% = 0.2 s)
        AE Lock             on/off: holds the exposure where it is; Compensation still
                            works. Not saved: the avatar always loads unlocked  (starts off)
        Metering            submenu: Scene / Subject / Focus Highlights / Depth Matrix
                            (one at a time; turning the selected one off = Scene)
                                                           (starts at Depth Matrix)
        Depth Matrix        submenu (used by Depth Matrix only):
          Meter Subject     submenu: Auto / Follow Focus / AF Point / Nearest Subject /
                            Whole Frame                           (starts at Auto)
          Preserve Scene Brightness  0% = every scene to middle grey, 100% = keep all of the
                            scene's own brightness                  (starts at 35%)
          Highlight Priority  100% = pull back all clipped highlights, 0% = lift all
                            crushed shadows                        (starts at 100%)
          Show AE Map       on/off: overlays the camera preview with the zones and their
                            weights (see below); never in photos      (starts off)
        Limits              submenu:
          Lowest Correction   the most it may darken: 0% = -8 EV, 100% = 0
                                                                  (starts at 75% = -6 EV)
          Highest Correction  the most it may brighten: 0% = 0, 100% = +8 EV
                                                                  (starts at 75% = +6 EV)
          Highlight Limit     share of the frame allowed to clip to white, 0.5% -> 100%;
                            100% = off; not used by Depth Matrix (starts at 0% = 0.5%)
        Reset Auto Exposure the seven dials back to their starting values
      Reset Color           Temperature, Tint, Contrast, Saturation, Dehaze and Vibrance
                            back to unchanged (Tone has its own reset)
    Vignette  (like Lightroom's Post-Crop Vignetting; follows the letterbox frame)
      Amount                0% darken . 50% none . 100% lighten       (starts at 50% = off)
      Midpoint              0% reaches the center . 100% corners only (starts at 50%)
      Roundness             0% rectangle . 50% frame-shaped . 100% circle (starts at 50%)
      Feather               0% hard edge . 100% very soft             (starts at 50%)
      Highlights            keeps bright spots bright when darkening  (starts at 0%)
      Style                 Highlight Priority (default), Color Priority, Paint Overlay
    AO & Reflections  (was "Ambient Occlusion"; camera only; needs a depth texture, see notes)
      Ambient Occlusion     darkens creases, corners and where things touch
      Strength              0% none . 50% normal . 100% strong        (starts at 50%)
      Radius                how far around each point it looks: 0% = 5 cm . 50% = 25 cm .
                            100% = 1.25 m, log scale                    (starts at 25 cm)
      Highlight Protection  bright, directly lit areas keep less AO (0% = same everywhere)
                                                                        (starts at 50%)
      Method                submenu, pick one (see notes):
        GTAO                horizon-based "ground-truth" AO (the default)
        GTAO Hybrid         GTAO's smooth sampling with RMAO's Thickness and falloff
        RMAO (Ray-Marched)  rays through the depth image
        Cone RMAO           RMAO with wider shadows around small nearby shapes
        MSVO                multi-scale volumetric obscurance
        Scalable AO         SAO, a spiral of weighted samples
        SSAO '07            the original 2007 screen-space AO
      Settings              submenu:
        Quality             work per pixel, log scale: 0% = 1x (normal) . 17% = 2x (about
                            the old High Quality) . 50% = 8x . 100% = 64x. Stops at 8x
                            unless Extended Quality is on. See notes      (starts at 1x)
        Extended Quality (to 64x)  lets Quality go above 8x. For photos: the preview's
                            frame rate drops a lot at high values           (starts off)
        Smoothing           smooths AO across the flat faces of low-poly meshes: 0% = off
                            (per face) . 33% = 2 cm . 100% = 6 cm; about one face wide.
                            Not used by MSVO or SSAO                    (starts at 2 cm)
        Thickness           GTAO Hybrid, RMAO, Cone RMAO: how thick surfaces are assumed to
                            be: 0% = 5 cm . 50% = 25 cm . 100% = 1.25 m, log scale. Smaller
                            lets light pass behind thin things (railings, arms, hair tufts)
                                                                        (starts at 25 cm)
        Color Bounce        GTAO Hybrid, RMAO, Cone RMAO: light and color bounced from
                            nearby surfaces (a red wall tints the floor beside it)
                                                                        (starts at 30%)
        Show AO Only        camera preview shows just the occlusion (white = none), for
                            tuning; never in the saved photo. An orange tint means the
                            older blocky fallback is in use (see notes). Moved here from
                            the AO menu to make room for Reflections
      Screen Space Reflections  submenu (see REFLECTIONS NOTES):
        Reflections         on/off                                      (starts off)
        Strength            how strong; stronger at grazing angles      (starts at 30%)
        Roughness           blur that grows with distance from the surface; 0% = sharp
                                                                        (starts at 10%)
        Floor Only          only surfaces facing up reflect             (starts on)
        Probe Fill          where a ray finds nothing on screen, use the world's
                            reflection probe instead                    (starts at 20%)
        Use Stochastic SSR  blurs like a real rough surface: sharp where things touch it,
                            softer with distance; costs more            (starts on)
        Settings            submenu:
          Quality           steps per ray, log: 0% = 16 . 50% = 32 . 100% = 64
          Max Distance      how far rays go, log: 0% = 1 m . 91% = 50 m . 100% = 75 m
                                                                        (starts at 50 m)
          16 / 64 / 256 Shared Rays  Stochastic only: rays each pixel uses, its neighbours'
                            included; more is smoother and slower       (starts at 64)
          Show Reflections Only  camera preview shows just the reflections on black, as
                            strong as they go into the picture, for tuning; never in the
                            saved photo. Auto exposure holds still while it's on
        Reset Reflections   every setting above back to its start (keeps the on/off switch)
      Reset AO              Strength, Radius, Highlight Protection and every Settings dial
                            back to their starting values (keeps the Method)
    Background Mask  (one distance split: the subject is closer than Background Distance,
                      the background is past it; needs a depth texture, see notes)
      Background Mask       turns the split on. Everything below needs it  (starts off)
      Distance >            where the background starts
        Background Distance 0% = 0.25 m . 100% = 10 m, log scale         (starts at 2 m)
        Follow Autofocus    on: the background starts behind whatever is in focus instead, so
                            the mask stays on your subject at any distance and zoom. Uses the
                            AF Point and Area Autofocus of Focus & Bokeh, also with Depth of
                            Field off. With Autofocus off it follows Focus Distance. (The app
                            turns Autofocus on with it; from this menu, do it yourself)
                                                                         (starts off)
        Distance Behind Subject  how far behind the focus the background starts:
                            0% = 0.05 m . 50% = 0.5 m . 100% = 5 m, log scale
                                                                         (starts at 0.5 m)
      Background Exposure   brightens or darkens the background, leaving the subject alone:
                            0% = -4 stops . 50% = unchanged . 100% = +4 stops
                                                                 (starts at 50% = 0 EV)
      Pop-Out Over Bars (GTA)
                            the subject is drawn over the letterbox bars    (starts on)
      Highlight Recovery >  keeps bright background lights at full strength so they turn
                            into clean, separate bokeh balls
        Highlight Recovery  turns the three dials below on                 (starts off)
        Keep Highlights     background lights brighter than this are left out of Background
                            Exposure: 0% = only white . 50% = 3 stops under white . 100% =
                            6 stops under white (soft 1-stop ramp)       (starts at 10%)
        Light Spacing       0% = keep every light . 100% = keep a light only if it's the
                            brightest within about 1.6 bokeh-ball widths; the weaker ones
                            fade into the background                       (starts at 50%)
        Light Boost         multiplies the kept lights: x1 to x32, log scale (starts at x1.5)
      Bar Tilt >
        Bar Tilt            0% = -45 deg . 50% = level . 100% = +45 deg (starts level)
        White Letterboxing  white bars instead of black                 (starts off)
        Tilt Wobble         the bars swing smoothly between -Bar Tilt and +Bar Tilt on
                            their own, so quick photos each get a different angle. Set Bar
                            Tilt to the biggest angle you want                 (starts off)
        Wobble Speed        full swings per second, log scale: 0% = 0.05 . 50% = 0.4 (one
                            every 2.5 s) . 100% = 3.2                      (starts at 50%)
      Reset Background Mask Background Distance, Background Exposure, the Highlight Recovery
                            dials, Bar Tilt and Wobble Speed back to their starting values
                            (keeps the switches)
      Backdrop >            one of your own pictures replaces everything behind your subject
        Backdrop            on/off; works with Background Mask off too     (starts off)
        Picture             which one (only listed when the avatar has pictures). One with a
                            foreground brings it along (see BACKDROP NOTES)
        Distance            the same dials as above: where the picture starts
        Blur With Depth of Field  off: the picture is always sharp. On: Depth of Field blurs
                            it evenly, like something far away             (starts off)
        Hide My Avatar        your avatar disappears from your camera, LensFX stays (see HIDE MY AVATAR)
    Metering  (camera preview only - never in the saved photo)
      ARRI False Color      ARRI ALEXA scale, rest of the image in grayscale:
                              purple  0-2.5%   Black Clip
                              blue    2.5-4%   Near Black
                              green   38-42%   Middle Gray
                              pink    52-56%   about +1 stop (skin)
                              yellow  97-99%   Near White
                              red     99-100%  White Clip
      Rainbow False Color   whole range as a rainbow: 0% violet ... 100% red, over 100% white
      Highlight Zebras      dark diagonal stripes on areas at or above Highlight Level
      Highlight Level       zebra threshold in signal %: the dial's % is the level (starts at 95%)
      Shadow Zebras         light-blue diagonal stripes (other direction) at or below Shadow Level
      Shadow Level          zebra threshold in signal %: the dial's % is the level (starts at 5%)
      Exposure Match        set to the VRChat camera's Exposure so metering reads what the
                            camera records (0% = -10, 71% = 0, 100% = +4). LensFX Controller
                            keeps this in sync automatically.
      Before / After >      the middle of the picture twice, side by side: left with LensFX, right
                            as VRChat drew it. In photos and prints too
        Before / After      turns it on      (starts off, and is off again in every new world or session)
        Divider Line        a thin white line between the halves            (starts on)
        Labels              "LensFX Grabpass" and "VRC Default" at the bottom (starts on)
      The two false colors are exclusive; zebras can be combined with either.
    Paint Overlay uses the "Paint Overlay Color" on LensFX_Mat (black by default).

AUTO EXPOSURE NOTES
  - A small pass meters the untouched picture (16 x 16 samples over the visible frame, the
    middle counting a bit more) and the Lens pass applies the result as a gain before
    everything else, so AO, bloom, flare, depth of field, color and false color all see the
    corrected exposure. VRChat's own camera Exposure is applied after LensFX, so it still
    adds on top, like extra compensation.
  - Metering picks one of four modes (a drop-down in LensFX Controller). All but Scene
    need depth and switch the depth light on; without usable depth they act like Scene.
  - Scene: a histogram of brightness; the average of its 40%-95%
    part (so dark corners and the few brightest spots don't count) is set to middle grey.
    A big bright sky or window still pulls it darker: use Subject or Depth Matrix for people.
  - Subject: the average brightness of what's near the focus distance (Autofocus's distance
    with Autofocus on, else Focus Distance; half weight at about +-35% of it) is set to
    middle grey. The sky never counts. With almost nothing near the focus (under about 3% of
    the frame) it falls back to Scene. It needs depth, so it switches the depth light on.
  - Focus Highlights: highlight metering for the plane of focus only. Only what's in focus
    counts (within the depth of field with Depth of Field on, blur under 0.4% of the frame
    height; else about +-10% of the focus distance), with a sharp cut-off, so a bright
    background or window never counts. The brightest part of it lands just below white
    (the camera Exposure from Exposure Match); Highlight Limit is the share of the in-focus
    part allowed to clip (0.5% = its brightest spot, at most 50%), and Compensation shifts
    it. 32 x 32 samples. With almost nothing in focus (under about 1% of the frame) it
    falls back to Scene. Focus Tilt is ignored (the meter uses a flat focal plane). Uses the
    depth light.
  - Depth Matrix: an 8 x 8 grid of zones (4 x 4 samples each), each with its average
    brightness and average depth. Zones are judged only by their depth, never by where they
    sit in the frame or how bright they are, because VRChat skies and floors can be any
    brightness:
      - Subject zones (near the subject distance, half weight at about +-35%) count most,
        the rest less the further they are in depth, and sky / far-plane zones very little,
        whatever their colour (a black space sky and a sunset are treated the same).
      - Target: middle grey, moved part of the way toward the scene's own average
        brightness by Preserve Scene Brightness, so a night club or horror map stays dark and a beach
        stays bright. Compensation adds on top.
      - With the subject at the target, whatever then clips (the brightest 4% of the
        weighted zones above white) or is crushed (the darkest 4%, sky left out, more than
        7 EV below white) is pulled back by Highlight Priority. The subject wins: it never
        moves more than 2 EV from its target and its own range stays inside. Zones are
        averages, so small lamps, neon signs and emissive particles may clip without
        dragging the exposure down. Highlight Limit isn't used.
      - Meter Subject: Follow Focus = the focus distance (Autofocus's with it on, else
        Focus Distance). AF Point = the depth under the AF point, even with Depth of Field
        off (place it with Pick AF Point). Nearest Subject = the nearest group of at least
        3 zones of similar depth in the middle of the frame (so railings and stray branches
        don't count). Whole Frame = no subject, only the sky counts less. Auto = Follow
        Focus with Depth of Field on, else AF Point if the AF point is off the centre, else
        Nearest Subject.
      - Show AE Map draws what the meter weighed, zone by zone (8 x 8 over the visible
        frame), over a dimmed grey picture: green = subject (greener = more of a subject),
        amber = the rest of the ground, blue = sky. The more a zone counts, the stronger its
        colour and the longer the white bar along its bottom edge (full = the zone that
        counts most). Red stripes mark the highlight end (the brightest 4% by weight),
        purple stripes the shadow end; bold while that end is actually moving the exposure
        (Highlight Priority), faint while it isn't. Camera preview only, over the false
        colour and zebras; Depth Matrix only. The meter stores the map in 192 more pixels of
        its data row while it's on (each runs the Depth Matrix meter), so it costs a little.
  - AE Lock (Action Menu, or the AE Lock box in LensFX Controller): holds the exposure
    where it is, like half-pressing a camera's shutter, until it's turned off. Done in game.
    Compensation still moves the locked exposure. Reset Auto Exposure turns it off.
  - Highlight Limit below 100% caps the exposure so no more than that share of the frame
    clips (using the camera Exposure from Exposure Match as white).
  - Smoothing happens in game, no app needed (Smoothing = how long it takes to settle,
    0-1 s). The meter pass stamps its reading into 10 pixels and a named GrabPass
    (_LensFXAEMeter) keeps them; on the next frame the meter reads that last reading back
    before the grab is refreshed and eases from it toward the new one. LensFX uses the
    smoothed exposure at once, photos included, so a photo matches the preview.
  - Hysteresis, like a camera's AE: a change in the reading smaller than 0.3 EV is ignored;
    once the exposure starts moving it keeps going until it's within 0.05 EV of the
    reading. Small flicker from moving subjects or lights doesn't make it hunt. A change of
    Compensation applies at once.
  - Auto exposure doesn't need LensFX Controller at all. (Older packages had the app
    smooth it over OSC as LensFX/AEApp and LensFX/AEHeld; those parameters are gone.)
  - Older packages used a Custom Render Texture (LensFX_AEMemory) for this. It never worked
    in VRChat and is gone: installing deletes its files from Assets/LensFX.
  - Unity fills a named grab once a frame, for the first view that draws the object. If that
    is ever your own view instead of the camera, the meter gets no last reading, and LensFX goes
    back to metering every frame on its own (the same happens with Smoothing at 0) until the
    camera is first again. There is nothing else that lasts from one frame to the next, so
    those frames can't be bridged.
  - The readout watermark carries the exposure the game used and its state. With the Spout
    Monitor open, LensFX Controller shows it: "In game: +1.20 EV, steady / adjusting /
    locked", or "not smoothed this frame" with a diagnosis in brackets: whether the named
    grab is the camera's size, whether last frame's reading was still in it when LensFX
    started drawing or was relayed by a mirror, who wrote it (camera preview or photo capture),
    and whether it's under 1 s old. It ends with how often the reading was intact over the
    last 10 s of readouts.
  - Mirrors: when a mirror (or a mirror-like reflection) is in the camera's shot, VRChat
    renders it right before the camera, and that render takes the once-a-frame named grab.
    LensFX then relays last frame's reading through the mirror's render and uses it as an
    anchor while a mirror is in the shot: changes within half a stop of it are ignored
    (no flicker), bigger ones are followed in 1/3-stop steps, without smoothing. The
    app says "anchored / following big changes while a mirror is in the shot". Smoothing
    picks up from there once the mirror is out of the shot. Nothing on an avatar can carry
    a value from one camera frame to the next while a mirror renders first, so this is as
    close as it gets in game.
  - If the diagnosis says "already GONE when LensFX started", something other than a mirror
    rendered the avatar first and replaced the reading.
  - It costs two extra full-frame copies (GrabPasses; the named one once a frame) every
    frame even while it's off, plus
    256 samples (1024 for Focus Highlights and Depth Matrix) for 6 pixels while it's on. If the camera picture has no alpha channel it
    can't pass the result on and does nothing (the same case as AO's 2x2 fallback).
  - It changes the exposure inside LensFX only; VRChat's camera Exposure value isn't moved.

COLOR NOTES
  - Temperature works like setting white balance on a camera: LensFX treats the image as
    6500 K-neutral, so dialing 3200 K makes it bluer (the camera "corrects" for tungsten
    light that isn't there) and 9000 K makes it warmer. Brightness stays the same.
  - Contrast pivots on 18% gray and keeps values above white (no clipping inside LensFX); with
    Exposure Match on, mid gray follows the camera's Exposure.
  - Dehaze (since Build 181) copies Lightroom's: its math was fitted to three test pictures
    exported from Lightroom at -100, -50, +50 and +100, and comes within 4 of 255 of them on
    average. It wasn't compared on real photos. Since Build 190 the haze color is picked
    as in Lightroom: from the spots whose darkest color channel is brightest, so strongly
    colored lights don't count. LensFX makes it a gray just as bright. Lightroom keeps its color,
    so a cyan, pale blue, pink or warm white light tints the whole picture: tick "Use Lightroom
    Dehaze Algorithm" under Dehaze in the app for that (off at first; app only, not in the
    menu). The darkest color channel around each pixel tells how much haze is in front of it.
    + takes that much out, - adds more where there is some already, so black stays black. High values are much
    stronger than before, so presets with Dehaze look different: plain gray walls and dark scenes
    get a lot darker at +100, as in Lightroom.
  - Highlights / Shadows / Whites / Blacks work on brightness only (colors keep their hue
    and saturation), measured against the camera's white, so they follow Exposure Match.
    Highlights and Shadows are local, like Lightroom's: each area is lifted or pulled down
    according to the brightness around it (an edge-aware blur, about 4% of the frame), so
    texture and detail keep their contrast instead of going flat. Whites and Blacks set the
    white and black points pixel by pixel; negative Whites also brings slightly blown areas
    back into range. Highlights or Shadows away from 50% cost 33 extra texture reads per
    pixel.
  - Order: dehaze, white balance, contrast, tone, saturation, vibrance.
  - Saturation and Vibrance (since Build 167) copy Lightroom's: their math was fitted to a color
    chart exported from Lightroom at many slider positions, and comes within 1 to 2 of 255 of it on
    average. Like in Lightroom, very vivid colors can clip and lose their shading. Presets saved with
    an older build and either slider away from 0 look a little different. Parts brighter than white
    change color like the brightest colors on the chart.
  - Color is applied after bloom and the anamorphic flare and before the vignette and
    metering, so false color and zebras read the color-adjusted image. The world's own color
    grading still comes after.

ANAMORPHIC FLARE NOTES
  - Streaks run along the Angle through every light brighter than the Threshold, fading out
    over the Length (how quickly: Falloff), in the Flare Color. Big lights make wider
    streaks (the streak is the light smeared sideways), so a lower Threshold makes more,
    softer streaks. Intensity sets the brightness at the light; each star arm is as bright
    as a single streak, so a star adds up to more light overall - lower Intensity a little.
  - Neutral Color: a red light makes a red streak, a white light a white one, each as bright
    as its strongest color.
  - Intensity: the dial is cubed into brightness, so most of the dial's travel goes to the
    subtle end (1% brightness is about a fifth of the way along).
  - Threshold is measured against the camera's white, which follows Exposure Match.
  - VRChat's vertical photo mode may render the frame sideways (the Spout stream shows it
    rotated). If so, horizontal streaks come out vertical in the photo; set Angle to 0% or
    100% (+/-90 deg) for streaks that run across a vertical photo.
  - How it works (since Build 165): streaks are smooth, so they are worked out at a small size
    and enlarged. Avatars can't make smaller render targets, but the frame's alpha channel is
    free once the AO has been read, so the small pictures sit in there, one per star arm (and
    per color with Neutral Color). The Lens pass collects the bright parts, the Streak pass
    draws them out over the Length, and the Finish pass enlarges them with the Thickness.
    At 1080p that takes about 13 reads per pixel instead of 115 for the standard streak, 38
    instead of 720 with Neutral Color, and 130 instead of 1900 for a neutral six-point star.
    Short, thin, neutral stars come out a little softer than the other shapes.
    If the camera's frame has no alpha channel (the same case where Show AO Only shows an
    orange tint), a grainier one-step version is used instead.
  - The second screen copy happens every frame whether or not the flare is on, in every view
    the avatar is drawn in (like the first one). A screen copy is cheap, but it isn't free.

AMBIENT OCCLUSION NOTES
  - Screen-space AO computed from the camera's depth texture, using the same depth light as
    the Background Mask (either toggle turns it on). If a world doesn't give a usable depth
    texture, AO simply does nothing there.
  - Transparent things (hair cards with alpha, particles, glass, water) aren't in the depth
    texture: they get no occlusion of their own, and the AO of whatever is behind them shows
    through. Objects without a shadow caster are missing from depth as well.
  - Method: GTAO ("ground-truth" ambient occlusion), the horizon-based technique modern games
    use. Surface directions are rebuilt from depth with a 2-pixel lookahead so silhouette
    edges stay clean. Light-colored surfaces darken less (multi-bounce), and AO fades out
    between 30 m and 80 m (AO Fade Start / End on LensFX_Mat).
  - Methods. All seven share Radius, Strength, Highlight Protection, Quality, the distance
    fade, the full-resolution smoothing and Show AO Only; only GTAO Hybrid, RMAO and Cone RMAO
    use Thickness and Color Bounce, and MSVO and SSAO don't use Smoothing (the app greys
    them out).
      GTAO: finds the highest "horizon" around each point in a few directions and works out
        how much sky is still open. Accurate and clean; thin objects shade a little less.
      MSVO: for a sphere around each point (at 3 sizes, 4 from Quality 2x) it measures how
        much is buried behind visible surfaces; half buried = open. Soft, broad shading and
        no surface directions needed. The original uses downsampled depth images, which
        avatars can't make, so here all sizes run in one pass.
      Scalable AO: McGuire's SAO estimator, a 7-turn spiral of samples (11 at 1x, 20 at 2x,
        up to 74 at 8x) weighted by how far above the surface they are. Crisp contact shading. Also
        a single-pass version (the original reads a depth mip chain).
      SSAO '07 (classic SSAO): Crytek's original technique from Crysis (2007). 8 points (16 at 2x, up to
        64 at 8x) in a small sphere around each point are checked against the depth image;
        half hidden = open, more = darker. Broad, soft and a little grainy, depth only. Two
        later fixes keep it usable: points come in mirrored pairs so flat and sloped surfaces
        stay clean, and something far in front of a point doesn't count, which removes the
        dark outline old SSAO drew on the background around characters.
  - GTAO Hybrid: GTAO's slices, but instead of keeping only the highest point on
    each side it keeps a 32-sector "visibility bitmask" (Therrien, Levesque & Gilet 2023).
    Each depth sample blocks only the band of directions between its front face and a back
    face Thickness behind it, so light passes behind thin things as with RMAO. Like RMAO,
    closer things count more (a band shrinks by 1 - (distance / Radius)^2), so it shades
    corners and things further out more strongly than GTAO. The sectors are spaced by GTAO's
    own cosine weighting, so it stays as smooth as GTAO: small nearby shapes such as hair
    tufts or clothing folds get broad, soft shadows rather than RMAO's tight, uneven ones.
    It looks like GTAO with RMAO's Thickness. Costs about the same as GTAO.
  - Cone RMAO: RMAO itself, fixed for small nearby shapes. Plain RMAO's few steps per ray
    bunch up right next to the pixel, and all of a pixel's rays use the same step offsets, so
    rays step over a hair tuft or fold a few cm away and its shadow stays a tight, dark edge.
    Cone RMAO spreads its 8 steps more evenly (10 at 2x Quality), gives each ray its own
    step offsets, and counts a ray that passes just in front of a surface rising above this
    one as partly blocked: by how close it came, relative to a cone 0.3 x the distance wide.
    Measured against RMAO with 48 rays per pixel (what RMAO is aiming for, far too slow to
    run), it gets about twice as close as plain RMAO: wider shadows around small shapes and
    darker corners, with RMAO's grain and contact shading. It's darker overall than RMAO;
    lower Strength a little if needed. Costs about a quarter to a third more than RMAO.
  - RMAO (Ray-Marched AO): screen-space ray tracing. Each pixel fires a few rays over its
    surface (8 at 2x Quality, up to 32 at 8x) and steps them through the depth image. A ray is blocked
    when it passes behind a visible surface by less than Thickness, so thin objects shade
    what's behind them softly instead of like solid blocks. Color Bounce adds light picked
    up from nearby surfaces. Like GTAO it only knows what's on screen. Real hardware ray
    tracing isn't available to avatars (VRChat keeps Unity's built-in render pipeline, and
    avatars can't run ray-tracing shaders or reach the world's geometry).
    Worlds usually bake their own bounce light, so keep Color Bounce low if colors look
    doubled.
  - RMAO and Cone RMAO at a distance: each ray starts a hair off the surface so a surface
    doesn't shade itself. That lift used to be 1% of the distance (5 cm at 5 m), which lifted
    far-away rays clean over small shapes like hair tufts, so their AO faded and broke up into
    blotches as you moved away. It's now capped at 2% of the AO Radius (5 mm at the default
    25 cm), so the AO keeps the same strength at any distance. To keep far-away surfaces from
    shading themselves without the big lift, a shape now has to stand at least one pixel above
    the surface to count, and surface directions are always measured across at least 3
    pixels when Smoothing is on.
  - Full resolution: AO is worked out in its own pass, kept in the frame's alpha channel,
    then smoothed over 4x4 pixels (8x8 from Quality 2x) without crossing depth edges. If a
    camera's frame has no alpha channel, LensFX falls back to computing it in 2x2 pixel
    blocks; Show AO Only tints orange when that happens.
  - Quality is a work multiplier: Qx costs about Q times 1x. Each method splits it between
    its counts (rays get more than steps, slices more than steps). Per pixel:
                         1x         2x         8x          64x
      GTAO, GTAO Hybrid  2 x 4      3 x 5      7 x 9       24 x 21   slices x steps each way
      RMAO               4 x 6      6 x 8      15 x 12     60 x 26   rays x steps
      Cone RMAO          4 x 8      6 x 10     15 x 17     60 x 34   rays x steps
      MSVO               3 x 4      4 x 7      4 x 23      4 x 137   sizes x point pairs
      Scalable AO        11         22         88          704       samples
      SSAO               4          8          32          256       point pairs
      Color Bounce       8          11         23          64        taps
    2x and up also smooths the stored AO over 8x8 pixels instead of 4x4. More rays mostly
    help RMAO: its shadows around small things widen toward the many-ray result.
    Above 8x needs Extended Quality. 64x is roughly 64 times the AO work every frame the
    camera shows, so expect the preview's frame rate to drop a lot; it's meant for photos.
    Frames bigger than 4K are held to the total work of 64x at 4K (an 8K photo gets up to
    16x), so one huge frame can't stall the graphics card long enough for Windows to reset
    the driver (which would crash VRChat). In LensFX Controller, the Reset to 1x button
    next to each Extended Quality checkbox (AO and bokeh) puts that Quality back to 1x.
  - Smoothing: surface directions come from the depth image, which only holds a low-poly
    mesh's flat faces (the camera never sees the mesh's smooth normals), so AO steps at every
    face edge with GTAO, both Hybrids, RMAO, Cone RMAO and Scalable AO. Smoothing measures
    the surface across about that distance instead of 1-2 pixels (central differences at
    full and half width, averaged), so the direction blends smoothly from face to face. A
    measurement only counts if the surface bends less than about 24 degrees to reach it,
    so sharp creases, separate objects and silhouettes aren't blended, and a face can't
    shade itself because of the tilt. Set it to about one face's width; too large starts
    to round off real edges. MSVO and SSAO don't use surface directions, which is why they
    were barely affected by faceting.
  - It's an approximation: a world with its own baked or post-processing AO will look better.
    Large Radius values on far-away scenery are limited to a share of the screen.
  - The camera's Focus / depth of field is applied after LensFX, so blurred areas blur the
    AO along with everything else.

DEPTH OF FIELD NOTES
  - Turn the VRChat camera's own Focus OFF while you use this, or the picture is blurred
    twice (VRChat's blur comes after LensFX). Needs the depth light, like AO and the Background Mask.
  - The blur is a real lens's: worked out from the camera's field of view (its Zoom), the
    Aperture and the focus distance (thin-lens circle of confusion, full frame). So like a
    real camera, a wide view barely blurs: at Zoom 45, f/1.4 focused at 2 m turns a distant
    background's lights into discs about 1.3% of the frame height across.
    Zoom in (higher Zoom value) or open the Aperture (down to f/0.25) for creamy
    backgrounds. Largest blur: discs half the frame height across (radius 25%); a lens's
    blur of the far background is finite anyway, so in practice only very close foreground
    reaches it. Blurs bigger than 5% of the frame height get more samples (up to 4x), so
    big bokeh stay solid.
  - There's no Sensor setting: at the same field of view, a bigger sensor blurs exactly
    like a wider aperture (blur goes with sensor size / f-number), so the Aperture goes
    below f/1 instead. Medium format at f/1 = f/0.7 here, 4x5 film at f/1 = f/0.25.
  - Autofocus looks at the AF point every frame (the nearest thing in a tiny cross, so a
    strand of hair counts). There's no focus "pull" between subjects: it snaps. In the Lens
    FX Controller, Depth of Field is in the Spout Monitor (in its scrolling part);
    Pick AF Point, next to Autofocus, sets the point by clicking the picture. Flip AF Pos
    mirrors it from left to right or back, and flashes Show Focus for a second.
    With the Spout Monitor open, the app's Focus Distance follows what autofocus found, so
    turning Autofocus off keeps that focus (LensFX writes the distance into the readout
    watermark, see below).
  - Area Autofocus (off by default) looks at a whole circle around the AF point: 96 looks,
    sorted by distance. The group that fills the most of the circle wins, and the focus is
    that group's average distance; anything clearly nearer or farther is ignored (a plain
    average of a face and the wall behind it would focus between them, on nothing). If a
    separate group in front fills about half as much or more, it wins instead, so a face
    beats a larger wall behind it. The middle of the circle counts twice as much as its rim.
    The sky counts as 1000 m. Show Focus draws the circle. Works with Focus Tilt, the
    metering modes that follow the focus, and Meter Subject's AF Point. It's worked out once
    per frame, so its size doesn't change the cost. Like the point, it snaps between subjects.
  - Readout watermark: while Autofocus or Auto Exposure is on, the camera preview (and so
    the Spout stream) carries the AF distance, the exposure and the in-game smoothing's
    diagnosis as a faint watermark over the whole frame: pixel pairs nudged +-1 level (of
    255) in a hashed pattern. VRChat's stream drops alpha, and VRChat's Exposure, the world's
    post-processing and the 8-bit conversion move single pixel values, so the app adds up
    each bit over thousands of pairs, where the picture cancels out and the nudge doesn't
    (reading a few frames together when the picture is very busy). Letterbox or pillarbox
    bars, the vignette, clipped areas and the metering overlays just carry less of it; the
    rest of the frame still does. It's invisible in practice and never in photos (preview
    only). The app needs numpy for it.
  - Focus Tilt (tilt-shift): the plane of sharp focus turns around the focus point (the
    AF point with Autofocus on, else the centre of the frame at Focus Distance), and every
    pixel gets its own focus distance where its view ray meets that plane. Around 60-80
    degrees gives the miniature look (a thin sharp band), or keeps a floor or street sharp
    from near to far. Show Focus draws the green band along the plane. Costs almost nothing.
  - Shift: the camera can't really move its lens, so LensFX redraws the tilted camera's
    picture as a level camera with a shifted lens would see it (a perspective correction).
    Set Vertical Shift to the camera's up/down tilt (the app's Match Camera Tilt button
    reads it from the camera) and buildings stop leaning in. With Auto Zoom to Hide Edges
    on it crops in so no edge shows; the more shift, the more it crops. Works on its own,
    with or without Depth of Field (Tilt-Shift must be on, as for Focus Tilt).
  - In LensFX Controller, Lens has an app-only switch: off sets Distortion, Mustache and
    Chromatic Aberration to zero, on brings your last amounts back. "Hold Left Alt to Enable
    Lens Corrections", in the app's Hotkeys section, applies them only while you hold that key
    with the VRChat camera open (Windows; the app must be running). Meanwhile
    the app ignores changes made to these three in game.
    Two more boxes show while it's ticked. With "Framing Guide" the camera preview has the outline
    of what the picture will hold once Distortion and Mustache apply; "Darken Outside" also makes
    everything outside the outline darker. Both go away while you hold Left Alt. VRChat doesn't
    mark every photo as one, so LensFX tells them by their size: a photo as large as the stream,
    taken without Left Alt, may show the guide. Pre-Capture leaves out the pictures that have it.
    Pop-Out Over Bars is off while you hold Left Alt and comes back when you let go.
  - In LensFX Controller, Tilt-Shift, Explosive Bokeh, Bloom, Anamorphic Flare and AO hide their
    controls while they're off. Presets saved before the Tilt-Shift switch existed turn it
    on when they use tilt or shift.
  - Explosive Bokeh: bokeh stay round in the middle of the frame and stretch into petals
    along the line from the centre, longer toward the edges (up to 3.5x in the corners at
    50% Stretch, 6x at 100%), thinner, with a sharp, brighter tip pointing outward; in
    front of the focus they point inward, as with a real lens. Works with every Bokeh
    Shape. Each light's petal follows where that light is in the frame. The gather spends
    its samples only inside the petal shape itself (wide at the base, narrowing to the
    tip), so petals stay as clean as round bokeh for close to the same cost: about 1.1x
    the samples of round bokeh on average at the default dials, about 1.25x at 100%.
    Tip Glow only changes brightness, never how solid a blurred foreground looks.
  - Bokeh: bright out-of-focus lights become discs in the aperture's shape. Like a real
    lens with a shaped aperture, bokeh in front of the focus are upside down (a heart
    behind the subject is upright, one in front points up). Detailed shapes (Paw Print,
    Fish, Star) get crisper with a higher Quality. A blurred
    foreground spreads softly over what's in focus behind it; the background never spreads
    over the subject.
  - Done after distortion, AO and bloom (so they're blurred too) and before the anamorphic
    flare and color, which are added to the blurred picture.
  - How: two passes. A small prefilter blurs each blurred pixel over about one gap between
    the main pass's samples (only with pixels on its own side of focus), then a golden-angle
    spiral of up to 64 samples (1x; 104 at 2x, 446 at 16x, 1176 at 64x; up to 4x more for big
    blurs, at most 1024, or 4096 with Extended Quality; small blurs take fewer, about 2 per
    pixel of their area plus a few for Quality) gathers each pixel's bokeh: a sample counts if this pixel lies inside that
    sample's bokeh shape. A clearly nearer, blurrier foreground is gathered separately and
    laid over the result by how much of this pixel its bokeh covers, so it fades out
    smoothly however big it is. Pixels in focus with no
    blurred foreground nearby cost almost nothing. The nearest thing in the frame is looked up
    once (96 x 54 looks), so shots with little in front of the focus skip most of the search
    for a blurred foreground. The focus distance is worked out once per frame too. Frames above 4K are held to the work of
    16x at 4K (64x with Extended Quality), so a huge photo can't stall the graphics card
    long enough for Windows to reset the driver.
  - In front of the focus, a blurred object turns see-through toward its own edges, like a
    real lens: its blur is spread both outward over what's behind and inward, letting what's
    behind show through. Inside its edge, what's behind is guessed from what's visible around
    the object (the camera can't see what it hides).
  - Limits (screen-space, like every avatar effect): the camera only sees the front surface,
    so what shows through a blurred foreground's edge is an estimate. Transparent hair, particles and glass
    don't write depth, so they take the blur of whatever is behind them. Very bright lights
    right at the edge of a blurred foreground can look speckled at 1x; raise Quality.
  - Off, it costs two extra screen copies per frame (the passes themselves skip).

REFLECTIONS NOTES
  - Two kinds, both screen-space. Classic (Use Stochastic SSR off) follows one mirror ray per
    pixel and blurs what it hits. Stochastic (the default) follows one random ray per pixel, spread the way a surface
    that rough reflects, and each pixel also uses its neighbours' rays (Shared Rays).
    Everything happens within one frame, so nothing trails or ghosts when things move, and
    photos match the preview. Photos use one step more Shared Rays (up to 256; 64 above 4K).
  - Surfaces reflect what the camera can see:
    something off screen or hidden behind something else can't be reflected, so those
    reflections fade out (or show the probe with Probe Fill). They fade at the frame's edges
    and towards Max Distance too.
  - Built from unnamed grabs only, so a mirror in the shot can't break it the way it broke the
    AE smoothing (checked in game).
  - Runs right after LensFX's first grab, before AO, auto exposure and the lens, so those all
    see the reflections. AO's color bounce sees classic reflections only, Light Spacing none.
  - Every surface counts as equally shiny (the shader can't see the world's materials), so
    Floor Only is on by default. Turn it off for wet-look walls, windows and everything else.
  - The reflection probe is the one where your avatar stands, not where the camera is, so
    Probe Fill can look wrong when the camera is far away. It starts at 20%.
  - Max Distance used to end at 50 m, now 75 m. VRChat keeps the dial's position, so an old
    20 m setting reads as about 27 m until you change it.
  - With Show AO Only on too, Show Reflections Only wins.
  - Switches on the depth light like AO (see BACKGROUND MASK NOTES).
  - Cost grows with Quality (steps per ray), Shared Rays (Stochastic) and the share of the
    frame that reflects.
  - The picture behind the letterbox bars still counts as on screen, so with bars on,
    reflections reach a little past the visible frame.

BACKGROUND MASK NOTES
  - Older versions called this section Pop-Out, with one "Pop-Out by Distance" switch. The
    Background Mask switch keeps its saved value; Pop-Out Over Bars (GTA) starts on, so it looks
    the same as before.
  - The Background Mask, Backdrop, Ambient Occlusion and Depth of Field add a tiny directional light (shadows on,
    lights nothing) under the LensFX object so the camera renders depth. It's only on for
    you, only while any of those toggles is on, but it may lower your avatar's performance rank. If a world doesn't give a usable
    depth texture, the bars are simply drawn as normal there.
  - Strong barrel: the corners stay at the corners and the middle gets magnified (up to
    16x at full strength), so it also gets softer. That's how a fisheye works on a normal
    picture - for the real look, widen the VRChat camera's field of view (raise Zoom) so the
    subject is back to size, and use a high resolution. Bloom keeps its on-screen size.
  - With strong Lens Distortion the pop-out edge can be a few pixels off, because the mask is
    taken before the image is distorted. Transparent things (particles, glass) aren't in the
    depth texture, so they don't pop out.
  - Background Exposure uses the same split as the bars: anything closer than Background
    Distance is the subject, everything else (including the sky) is background, with a slight
    blend over +-3% of the distance and an anti-aliased outline. It's applied first, like a
    real exposure change, so AO, bloom and color all see the adjusted brightness; the flare
    streaks still go by the unadjusted brightness. Transparent parts of an avatar (some hair
    cards, glass) aren't in the depth texture, so they count as background. VRChat avatars
    often can't go darker than a minimum brightness in dark worlds; to balance that, lower
    the camera's Exposure and raise Background Exposure by the same amount.
  - Highlight Recovery works on the background only (the same mask as Background Exposure)
    and needs its own switch on and Keep Highlights above 0%. Typical use: Background Exposure down
    2-4 stops, Keep Highlights 40-70%, then Light Spacing until the balls stop piling up.
    Light Spacing measures "1.6 ball widths" from the Depth of Field blur at each light, so
    it thins more where the bokeh is bigger; with Depth of Field off it uses about 1% of
    the frame height. Lights that lose the spacing test fade down to the darkened
    background rather than vanishing. Light Boost happens before Depth of Field, so the
    balls get the extra brightness; bloom doesn't see the boost, the flare does.
  - Cost: Highlight Recovery adds two full-frame grabs every frame (even when it's off) plus a
    small pre-pass that finds the brightest light in each 8x8-pixel block. With Light
    Spacing on, each bright background pixel looks at 8-64 of those blocks around it.
    Spacing has a 30%-of-frame-height cap on how far it looks.
  - Bar Tilt turns the bars into slanted strips around the image center. At 16:9 there are
    no bars, so there's nothing to tilt. The vignette tilts with the frame.
  - White Letterboxing matches the camera's white through Exposure Match, which LensFX
    Controller keeps set. Without the app, bars look gray when the camera's Exposure is
    below 0 (set Metering > Exposure Match to the same value to fix that).
  - Tilt Wobble runs on the shader's clock: the angle is Bar Tilt x sin(time x speed), so
    it spends a bit longer near the ends of the swing than in the middle. Pop-Out Over Bars (GTA)
    and the vignette follow it. What you see in the preview is what the photo gets at that moment.
  - Older versions had an "Avatars Over Bars" option that changed stencil settings on Poiyomi
    materials. Install and Remove now put those settings back. Locked materials can't be
    changed: unlock them in the Poiyomi inspector and run Install again.

BACKDROP NOTES
  - Pictures come from Assets/LensFX Backdrops (created by the package). PNG and JPG are read
    at full quality; 1920 x 1080 is used as it is, other sizes are scaled and cropped to fill
    16:9. Your files are never changed. Install packs them into Assets/LensFX/LensFX_Backdrops.asset:
    about 2 MB each on the avatar and in video memory. Up to 32, in order of their file names;
    a preset remembers the number, so adding a picture in between shifts it.
  - A foreground, to have things in front of your subject: give a PNG with see-through parts the
    name of its backdrop plus _FG, "beach_FG.png" for "beach.png", and put it in the same folder.
    It then always comes with that backdrop. Make both the same size: they're cropped alike.
    - It covers the whole frame. You can also paint your own bars into it.
    - While a backdrop with a foreground shows, the aspect ratio is 16:9 (no letterbox bars) and
      Pop-Out Over Bars (GTA) is off, whatever the menu says. Your own settings come back
      with the next picture that has none.
    - It's always sharp, keeps its own colors like the backdrop, and hides bloom and flares
      behind it. The vignette darkens both alike. Autofocus and Auto Exposure look at your
      subject as if it weren't there.
    - It takes another 2 MB or so. It isn't listed as a picture of its own. If no backdrop has
      its name, Install says so and in the Unity Console.
  - The picture fills the whole frame and the letterbox bars go over it. In portrait it turns
    with the camera so it stays upright, and is cropped to fill.
  - Everything closer than the distance stays, the floor in front of your subject included. Frame
    from the waist up, or set the distance just behind your subject. Follow Autofocus does that
    by itself.
  - The picture keeps its own colors: the camera's Exposure, Auto Exposure and the Color section
    don't change it. The vignette does, bloom and flares from your subject spread over it, and
    the world's own color grading comes after LensFX as always.
  - The hidden world doesn't glow, flare or count for Auto Exposure.
  - Glass, particles and other things without depth in front of the background disappear with it.
  - It needs depth, like the Background Mask. In a world that gives the camera none, the world
    shows as usual, and the app says so with the Spout Monitor open.
  - The pictures' names reach the app as unused avatar parameters (LensFX/BackdropName/...
    and LensFX/BackdropFG/...).
    They aren't synced and cost no parameter memory.

HIDE MY AVATAR
  Hides your own avatar from the camera, its shadow included, while LensFX on it keeps working. In
  the app: Camera section. In game: Background Mask > Backdrop > Hide My Avatar.
  - Only you see it: in your camera, photos and prints. Everyone else sees you as always, in
    their photos too.
  - You don't see yourself either, also not in mirrors. That stays so until you untick it,
    whether the VRChat camera is open or not.
  - It goes off when the app closes and when you change avatars. If the app crashes, untick it in
    game or start the app again.
  - Lights, sounds and contacts on your avatar keep working.
  - It's one more switch in the FX layer LensFX already has, next to the depth light's. It adds no
    layer of its own, and it renames and moves nothing.
  - Which meshes to hide is worked out at every upload, after VRCFury, Modular Avatar and
    optimizers are done, so outfits you add later only need an upload.
  - It only uses checkboxes that none of your toggles use: the mesh's own, or else its object's, or
    that of an object around it. In the last two cases PhysBones and constraints in there pause
    while you're hidden. If something else is in there too (contacts, sounds, lights), the mesh
    stays visible, and so does one with the same name and place as another. The Unity Console
    lists them with the reason after the upload ("[LensFX] Hide My Avatar covers ...").

BEFORE / AFTER NOTES
  - One shot, for showing what LensFX does. You see the middle half of the frame, so keep your
    subject in the middle. The right half is the same as Bypass: no bars, no color correction.
  - Left and right are the photo's: with the camera on its side the halves turn with it.
  - Auto exposure, bloom and the lens still work with the whole picture, so the left half looks just
    like the middle of a normal photo.
  - Off for HDR Photo and while the app shows its color chart or reads the gray card.
  - With a mirror in the shot, Reflections and the Backdrop are off while this is on (the
    untouched picture couldn't be kept otherwise), and a strong background blur can look a little
    different right at the edges of the left half. The Spout Monitor says so.
  - In LensFX Controller it has its own section. Presets don't contain it, so you can switch between
    presets while it's on. Pick AF Point and Pick Manual WB work in both halves.

METERING NOTES
  - Levels are Rec.709 signal percent, like a camera monitor. Metering looks at the image
    after LensFX's own effects but before the letterbox bars, so bars are never measured.
  - VRChat's camera Exposure is applied AFTER LensFX, so LensFX can't see it. Exposure Match
    tells LensFX what it is: metering then measures as if it were applied, and the overlay
    colors are pre-compensated so they still look right. LensFX Controller sets it for you.
    If overlay colors look washed out or dark at extreme exposures, the camera may not be
    rendering in HDR, which limits how far they can be compensated.
  - The world's own color grading / tone mapping is still applied after LensFX, so highlight
    readings in heavily graded worlds can be somewhat off.
  - The stream camera shows the preview, so metering shows in streams/recordings too.
  - Zebra stripe width and crawl speed are on LensFX_Mat (Metering section).

PERFORMANCE MONITOR (IN THE APP)
  LensFX Controller > Spout Monitor > Performance shows VRChat's frame rate and how long the
  graphics card works on each of its frames. Measure Effects switches each effect that's on off
  and back on, three times, and lists how many milliseconds a frame it adds with your current
  settings. Hold the camera still meanwhile. The avatar's part is LensFX/Perf, a hidden
  parameter (never saved) that puts the frame time in the preview's readout watermark.

HDR PHOTO, FOR LIGHTROOM (FROM THE APP)
  Tick HDR Photo (DNG) in the app's Camera section, then take photos in VRChat as usual. The
  app writes a DNG beside each one: 16-bit floating point, about 20 stops of light, so bright
  areas can be pulled down and shadows lifted in Lightroom without banding.
  - The DNG is half the photo's width and height (8K photo: 4K DNG; 4K: 1080p), because the
    photo carries the light split over four quarters. The photo itself looks scrambled; keep or
    delete it. The camera preview and the stream don't change.
  - Included: depth of field, ambient occlusion, reflections, bloom, flare, lens corrections.
    Not included: the Color section, vignette, letterbox bars, metering, watermarks.
  - A world's own color grading is undone with a chart hidden in the photo. A world's vignette,
    grain or strong glow can't be undone yet: the app then says so instead of saving a bad DNG.
  - The photo size has to be larger than the camera's stream (for example 4K or 8K photos with a
    1440p stream): LensFX tells a photo from the preview by its size. After changing VRChat's
    photo size, the first photo only teaches the app the new size; take it again.
  - Leave VRChat's camera filters off. The app has to be running, and it switches HDR Photo off
    when it closes.

AUTO WB AT HEAD: WHITE BALANCE WITHOUT ANYTHING GRAY IN THE PICTURE (FROM THE APP)
  LensFX puts a gray card on your avatar ("LensFX Gray Card"), lit by the world the way an avatar
  is: light probes, the sun with its shadows, and real-time lights. In the Spout Monitor's White
  Balance section:
  - Auto WB at Head: point the camera at yourself (your head in the frame) and press it. LensFX shows
    itself the card at your head, turned to the camera, reads the light on it and hides it again;
    you see a black and white pattern flash on the camera, and Temperature and Tint are set so
    the card would be gray. Don't take a photo during the flash. Press it again wherever the
    light is different. The card itself is never visible, to you or anyone else.
  - White balance is one setting for the whole picture, so with mixed light only the card's place
    comes out neutral.
  - Very blue, amber or otherwise strongly colored light: where Temperature (2500-12000 K) and
    Tint run out, Extra Red and Extra Blue (up to 6 EV each way, in the app under Color >
    Show Extended White Balance) do the rest. Pick Manual WB uses them too. Reset WB, the
    Kelvin presets and Reset Color, also in game, set them back to 0. Light of one single pure
    color still can't be balanced: there's nothing in the other colors to bring up.
  - It measures the world's light, not its color grading; Neutralize World Grading is for that,
    and the two work together. Worlds with VRC Light Volumes: the card uses the normal light probes.

AUTO WB AT FOCUS: WHITE BALANCE FOR WHOEVER IS IN FOCUS (FROM THE APP)
  For subjects with nothing gray or white on them. Focus on them (autofocus or Focus Distance), press
  Auto WB at Focus in the Spout Monitor, and hold the camera still for about a second.
  - A white spotlight that only you can see ("LensFX Focus Light" on your avatar) blinks at the subject
    from up to 2 m in front of them. LensFX compares up to 105 spots in focus with the light off
    and on: what each spot gains is its own color, and the rest is the color of the world's light.
    The world's lights are in both readings, so they don't spoil it. The light goes brighter or
    dimmer by itself until it shows clearly, and it's always off again before the balance is set.
  - The readings stay under the buttons: light off, light on, the difference, the world's light,
    how bright your light was, how many spots were used, how sure the result is and how long it took.
  - If it can't tell, it says why and leaves your white balance alone: the subject or the light on them
    keeps changing, nothing is in focus, or the light hardly changes them. Avatars that ignore
    extra lights, or are already at their shader's full brightness, can't be measured this way.
  - Don't take a photo while the pattern shows. The light stays on for you if the app crashes in the
    middle of a reading: start the app again, or reset the avatar.
  - The light is one more light on your avatar. Off or not, VRChat counts it, and more than one
    light makes the performance rank Very Poor.

WORLD COLORS: TAKING OUT A WORLD'S COLOR GRADING (FROM THE APP)
  Many worlds tint the whole picture, add contrast or squeeze the highlights, after LensFX. With
  the camera open and streaming, press Neutralize World Grading in the Spout Monitor and don't take
  a photo for about 4 seconds (longer in worlds with film grain or flickering light): LensFX shows
  a color chart, and the app reads from the stream what the world does to colors. The camera's
  Exposure moves by itself meanwhile and then goes back to yours. From then on LensFX corrects the
  picture before the grading, so VRChat's photos, prints, the preview and the stream come out
  neutral. Your own Color settings stay.
  - One calibration holds at every camera Exposure: the app adjusts the correction whenever you change
    it. Worlds neutralized before Build 139 need it once more; until then their old calibration only
    fits the Exposure it was made at. Where a world caps its whites below full white, they stay gray
    at a low Exposure.
    To calibrate for one Exposure only, untick Exposure Correction: Neutralize World Grading then
    measures at the Exposure you have, without moving it, and the correction stays the same when you
    change Exposure. Unticking it in a world that's already neutralized keeps the correction as it is
    for the Exposure you have then.
  - Some worlds change their own brightness, with automatic exposure or a moving sun. The app measures
    that during the calibration, takes it out and says by how much. It can take a little longer.
    Afterwards pictures still get brighter and darker with the world; colors fit best while it's
    about as bright as when you pressed the button.
  - World Colors: untick it for the world's own look. What was measured is kept.
  - Reset Grading forgets what was measured in this world. Other worlds keep theirs.
  - Strength keeps some of the world's look.
  - Three rows of patches show what it does: 12 everyday colors as the world shows them, with LensFX
    (at your Strength), and as they really are. "match" is how close they come to the true
    colors on average (100% = the same); point at it or at a patch for the numbers. "This world adds"
    says what the world's own grading does, which is what LensFX takes out.
    Worked out from the calibration, so worlds you've neutralized before show it as well. Some colors
    a world can't show at all; those stay off.
  - Show Calibration Chart puts the chart on the camera until you untick it, to show other players
    what the correction does. It's corrected exactly as your picture is at the time: at your
    Strength, uncorrected with World Colors unticked or in a world you haven't neutralized, and
    wrong if the correction is wrong. Other players don't see your camera's effects live, so take a
    print or a photo of it. It goes away when you close the Spout Monitor or change worlds or
    avatars.
  - Calibrations are remembered per world. Neutralize again if a world changes its colors with the
    place or the time. A world's vignette, glow, grain and automatic exposure aren't corrected,
    and very vivid colors that the grading can't produce come out as close as it can get.
  - HDR photos aren't touched by this; they have their own chart. The app switches the correction
    off when it closes.

VR MODE (IN THE APP)
  One large window with the camera's picture and only the main controls on top of it, for a
  laser pointer in a headset. Show it with your desktop overlay (XSOverlay, Desktop+ or similar).
  - Open it with VR Mode at the top of LensFX Controller; Exit VR Mode is under the button
    with three lines (More). Or start "LensFX VR Mode.pyw": the app puts it in its own folder the first time it runs, and the two have to
    stay in the same folder. If the app is already running, that switches it to VR Mode.
  - The picture comes from the Spout stream: VRChat's camera in Stream mode with Spout Stream on.
  - One click on a menu button only opens its menu. Two quick clicks put everything in that menu back
    to what the loaded preset has (with none loaded, to how LensFX starts).
    Two quick clicks on a slider do the same for that slider only. Presets leave Exposure
    and AE Compensation alone, so two quick clicks put those to 0 EV.
  - Drag a slider from anywhere along its line: it moves from the value it has, by as much as you drag.
    A single click on it changes nothing.
  - Hold a menu button and drag left or right to move that menu's main slider, from the value it has.
    You don't have to aim at the slider. About half the window's width is the whole slider, for every
    button. Tone, Aspect and Preset have no main slider to drag. With Auto Exposure on, dragging
    Exposure moves AE Compensation.
  - A menu closes 5 seconds after the last press or drag. A click on the picture aims the autofocus.
  - With Blur on, Show Focus appears in game for a quarter of a second when you aim the autofocus, and
    while you slide the aperture or the Area Radius, until a quarter of a second after you let go.
  - VRChat takes Zoom and Exposure only while its camera is open. If you change one with the camera
    closed, a message says so.
  - Moving an effect's slider switches that effect on. Exposure has 0 EV in the middle.
  - Tone has Dehaze, Vibrance and Saturation. Its button shows all three, like D+0 V+25 S-12.
  - Exposure also has a button for each false color. Each click goes on to the next setting: Off, Adjust
    Only (shows while you change the exposure here and a quarter of a second longer), Always On. Only one
    of the two at a time. Resetting Exposure leaves them as they are.
  - Auto Exposure sets the camera's Exposure to 0 EV, and the slider becomes AE Compensation. Switching
    it off leaves Exposure at 0 EV.
  - Keep AF Zone After Timeout keeps the autofocus circle on the picture once the menus have closed, in
    this window only. Show Focus is the in-game one.
  - Always on Top (under More, on at first) keeps this window above your others, so the laser's clicks
    land on it.
  - Fullscreen (under the three lines, too) fills the monitor. Switch it off there or with Esc.
  - Underscan (under the three lines, off at first): off, the picture fills the window and the buttons
    lie over it, see-through. They hide 5 seconds after the pointer last moved, once no menu is open; any
    movement over the window brings them back. A click while they're hidden only does that.
    On, the buttons get their own black bars above and below the picture and always stay.
  - Timeout UI (under the three lines, on at first): switch it off to keep the buttons over the picture
    all the time. Menus still close.
  - Open as Print (under the three lines, on at first): whenever the VRChat camera opens during VR Mode, it's
    switched to Print. You can still change modes by hand after that. The normal window has its own setting
    for this, Open camera as Print in the Spout Monitor.
  - Roll Level and Pitch Level (under the three lines, off at first): a spirit level over the picture in this
    window only, never in game or in photos. Each click goes on: Off, Edge (only the ends of the line), Line
    (the whole line), All (with the graduations). With Edge and Line, two short black lines show where the
    ends belong when it's level. The roll horizon goes from edge to edge and tilts like the
    real horizon. The short pitch bar sinks when the camera looks up and rises when it looks down, up to
    14 degrees. Each turns green within half a degree of level. The scales have a mark every 2 degrees and a longer
    one every 10. With the camera held upright, the nearest quarter turn counts as level.
  - R Grip + R Stick to Zoom (under the three lines, on at first): hold the right controller's grip and
    push the right stick forward to zoom in, back to zoom out. The further you push, the faster it goes.
  - LR Grip + R Stick for Exposure (under the three lines, on at first): hold both grips and push the right
    stick forward for brighter, back for darker, up to 2 EV a second. To go from zoom to exposure, keep the
    right grip and add the left one. With Auto Exposure on it changes AE Compensation.
  - Both work through SteamVR, while VR Mode and the VRChat camera are open. They need a small extra package
    (openvr, 1.4 MB) and stay off without it: click one of the toggles twice to install it. A line above
    the menu says whether SteamVR and the controllers were found. VRChat gets the grips and the stick
    too. To use other buttons, look for LensFX Controller in SteamVR's controller settings.
  - Autofocus always uses the circle here (Area Autofocus), Pick Manual AWB always 5 x 5 pixels, and Lens
    Corrections don't wait for Left Alt. Your own settings for these come back when you leave.

HOTKEYS (FROM THE APP, WINDOWS)
  In the Hotkeys section, under Vignette: tick Show Hotkeys to see them. Hidden ones keep working.
  Left Ctrl + scroll changes Exposure (0.25 EV a notch, up = brighter),
  Left Shift + scroll changes Zoom (5% a notch, up = higher). They work while the VRChat camera is open and
  VRChat or the app is in front. VRChat still gets the wheel too, so something held in your hand may move.
  Under the same conditions, holding Left Ctrl + Left Shift shows Rainbow false color, and scrolling
  meanwhile changes Exposure. Holding Tab shows Show Focus (Depth of Field has to be on), and the scroll
  shortcuts do nothing meanwhile; Alt + Tab doesn't count. Your own settings come back when you let go.
  Tapping Tab (under a quarter of a second) flips the AF position left to right, then shows the new one
  for a quarter of a second.
  Left Shift + a direction key (W A S D, Q, E, arrows) sprints while you fly the camera: the app sets
  VRChat's Fly Speed to the Sprint Speed under that checkbox (9 at first, 15 at most) and puts your
  Fly Speed back when you let go. Fly Speed beside it is the one in VRChat's camera menu: change
  it in either place (VRChat's changes count again 1 second after a sprint). Current Speed shows what
  VRChat has right now. Zooming with Left Shift + scroll works at the same time. Only with VRChat in
  front.
  Pressing the tilde key (left of 1) switches the Backdrop on or off; VRChat gets that key too.
  The app's own photos and Pre-Capture leave both views out. VRChat still gets Ctrl and Shift, but
  not Tab: while its camera is open and the Tab box is ticked, the app holds Tab back so that it doesn't
  free your mouse cursor. Untick the box when you need Tab in VRChat with the camera open.

REMINDERS WHEN THE CAMERA OPENS (FROM THE APP)
  With Pre-Capture on in the Spout Monitor, "PRECAPTURE ON - 1440P" shows on the camera preview
  for a second whenever the camera opens; the size is the stream's, which the saved frames have.
  With HDR Photo on, "HDR ON - 4K" does the same with the size of the DNG: half your photo size,
  as the app last saw it in a VRChat photo. Sizes other than 540P, 720P, 1080P, 1440P, 4K and 8K
  aren't named. With Depth of Field and Autofocus on, Show Focus flashes too, so you see where the
  AF point or area is; it also shows for a quarter of a second when you pick an AF point in the
  Spout Monitor. Untick HUD Reminder beside any of them to leave it out. Pre-Capture leaves those
  frames out; a photo taken within that second may show the reminder.
  The avatar's part is LensFX/PreCapNote, a hidden parameter (never saved).

BYPASS (FOR RAW CAPTURES)
  - LensFX/Bypass is a hidden parameter (no menu control, never saved): 1 switches the whole
    effect off, so the camera shows exactly what it would without LensFX. LensFX
    Controller's Bypass button (top bar) switches it on and off, and "Take Photo + Raw" (in
    the Spout Monitor) sets it for about half a second to grab the raw frame, then puts it
    back. Pick Manual WB, also in VR Mode, sets it as long as you're picking, so photos taken
    in VRChat meanwhile have no effects. Avatars installed with an older installer
    don't have it, so their "raw" shot would still have the effects - run Install again.

TWEAK
  The menu sliders control the effects in game; the matching values on
  Assets/LensFX/LensFX_Mat.mat are only an editor preview and get overridden.
  Starting values and slider ranges are set at the top of Editor/LensFXInstaller.cs
  (the DrivenProps list) - edit them and run Install again.
  Other options on the material (bar color, preview bar opacity, Photo Capture Only,
  Auto Zoom) are not in the menu and do apply in game.

REMOVE
  Right-click your avatar > LensFX > Remove from This Avatar  (Ctrl+Z undoes it)

NOTES
  - Some video players write broken pixels. LensFX replaces those with their neighbours first,
    so blur and color bounce can't spread them into black blots.
  - PC only (uses GrabPass, which Quest doesn't support). Two screen copies per frame.
  - Other shaders that copy the screen: some world shaders use a copy named _GrabTexture, the name
    Unity also gives LensFX's own copies. While such a thing is in the camera's view, LensFX can get
    that shader's earlier picture, from before players were drawn. LensFX checks for this. When it
    happens it works from a copy of its own instead, without Depth of Field, flare, Reflections,
    Highlight Recovery and HDR Photo, and the Spout Monitor says so. With a mirror in the shot as
    well, that copy isn't the camera's, and the picture there stays as with Bypass.
  - Turning off "Local User" in the camera's Mask settings hides your avatar from the
    camera, which hides LensFX too. Leave it on and use Hide My Avatar instead.
  - Running Install again is safe; it updates everything in place.
  - Generated clips and menus go in Assets/LensFX/Generated/<avatar name>/.
