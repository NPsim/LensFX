// Camera-only lens effects for VRChat avatars (PC only - GrabPass is not supported on Quest).
// Letterbox / pillarbox framing, barrel / pincushion distortion, chromatic aberration, bloom,
// Lightroom-style post-crop vignette, tiltable letterbox, distance "pop-out" (things near the
// camera drawn over the bars), white balance (Kelvin + tint), saturation, screen-space ambient
// occlusion, depth of field with shaped bokeh, anamorphic lens flare, and metering (ARRI / rainbow false color, zebras) on the preview.
// Only draws when VRChat's handheld camera is rendering (_VRChatCameraMode), never in your
// normal view or in mirrors. Gate the object with IsLocal so other players' cameras don't get it.
//
// Pass order:  AE carry (last frame's meter bytes from _LensFXAEMeter into row 0, alpha only) -> Mark (3 pixels, see MarkIn)
//              -> GrabPass -> Clean (replaces pixels that aren't numbers) -> City Lights local maxima (alpha only; skipped unless Light Spacing
//              is on) -> named GrabPass _LensFXCityMax (also the untouched picture for Before / After) ->
//              Reflections (classic: colour. Stochastic: ray distances in alpha -> GrabPass -> resolve; that grab always runs) ->
//              AO (alpha only) -> Backdrop cut-out (colour only; skipped unless a backdrop shows) -> GrabPass -> Auto Exposure meter (alpha of 10 pixels;
//              smoothed from the last frame's reading) -> named GrabPass _LensFXAEMeter (that
//              reading, for the next frame's meter) -> GrabPass ->
//              Lens (opaque; the flare's bright parts, small, in alpha) -> GrabPass ->
//              DoF Prefilter (color only), Haze Cells (alpha of the last rows) -> GrabPass -> DoF Gather (color only), Haze Fit (alpha) ->
//              GrabPass -> DoF Smooth (color only), Flare Streak (alpha only, in small), Haze Smooth (alpha) -> GrabPass ->
//              Finish (opaque; readout watermark) -> Rescue (instead of Lens to Finish, see MarkIn) -> Bars (with optional depth pop-out; watermark)
// Lens:   auto exposure gain -> distortion + CA -> ambient occlusion -> backdrop -> bloom      (+ the flare's bright parts into alpha)
// Finish: anamorphic flare -> dehaze -> white balance -> contrast -> saturation -> vibrance ->
//         backdrop's foreground -> vignette -> metering
// Ambient occlusion: _AOMethod picks GTAO, GTAO Hybrid (GTAO sampling with RMAO's thickness and
// falloff), RMAO (ray-marched), Cone RMAO (RMAO with better-spread steps and soft cone hits),
// MSVO, Scalable AO or classic SSAO. GTAO Hybrid, RMAO and Cone RMAO can add color bounce. All share the full-resolution storage, smoothing, Strength and Highlight Protection.

Shader "LensFX/CameraOnlyLensFX"
{
    Properties
    {
        _LensFXBuild ("LensFX Build 196 - 2027-01-01 - fa15c9 (build info only)", Float) = 0
        [Header(Visibility)]
        [ToggleUI] _Enabled ("Enabled", Float) = 1
        [Enum(Camera Preview and Photo,0,Photo Capture Only,1)] _PhotoOnly ("Lens FX Show In", Float) = 0

        [Header(Letterbox)]
        [ToggleUI] _Letterbox ("Letterbox Enabled", Float) = 1
        [ToggleUI] _UsePresets ("Use Menu Control", Float) = 1
        _AspectSelect ("Menu Value (driven by menu)", Range(0, 1)) = 0
        _MaxAspect ("Widest Ratio", Range(1, 4)) = 3.5555556
        _ZeroAspect ("Default Ratio (menu value 0)", Range(0.25, 4)) = 1.7777778
        _Aspect ("Manual Aspect Ratio (width / height)", Range(0.25, 4)) = 2.39
        _BarColor ("Bar Color", Color) = (0, 0, 0, 1)
        [ToggleUI] _BarWhite ("White Letterboxing (instead of Bar Color)", Float) = 0
        _PreviewBarOpacity ("Bar Opacity in Preview", Range(0, 1)) = 1
        [ToggleUI] _FitLensToFrame ("Fit Distortion to Letterbox Frame", Float) = 1
        _BarTilt ("Bar Tilt (degrees; with Wobble, the swing's peak)", Range(-45, 45)) = 0
        [ToggleUI] _BarWobble ("Tilt Wobble (swing between -Tilt and +Tilt)", Float) = 0
        _BarWobbleSpeed01 ("Wobble Speed (log: 0 = 0.05, 0.5 = 0.4, 1 = 3.2 swings/s)", Range(0, 1)) = 0.5

        [Header(Before and After)]
        [ToggleUI] _SideBySide ("Before / After: the middle of the picture twice, with LensFX and without", Float) = 0
        [ToggleUI] _SideLine ("Divider Line", Float) = 1
        [ToggleUI] _SideLabels ("Labels", Float) = 1

        [Header(Background Mask (splits subject and background by distance))]
        [ToggleUI] _PopDepthOn ("Background Mask", Float) = 0
        _PopDistance01 ("Background Distance (0 = 0.25 m, 1 = 10 m)", Range(0, 1)) = 0.5637
        [ToggleUI] _PopFollow ("Follow Autofocus: the background starts behind whatever is in focus", Float) = 0
        _PopBehind01 ("Distance Behind Subject (log: 0 = 0.05 m, 0.5 = 0.5 m, 1 = 5 m)", Range(0, 1)) = 0.5
        [ToggleUI] _BackdropOn ("Backdrop: a picture replaces everything behind the subject", Float) = 0
        _BackdropIndex ("Backdrop Picture (0 = the first)", Range(0, 31)) = 0
        [ToggleUI] _BackdropBlur ("Backdrop: Blur With Depth of Field", Float) = 0
        [NoScaleOffset] _Backdrops ("Backdrop Pictures (packed by Install)", 2DArray) = "" {}
        [HideInInspector] _BackdropCount ("Backdrop Picture Count (set by Install)", Float) = 0
        [HideInInspector] _BackdropFrontA ("Backdrops 1 to 16 with a foreground, as bits (set by Install)", Float) = 0
        [HideInInspector] _BackdropFrontB ("Backdrops 17 to 32 with a foreground, as bits (set by Install)", Float) = 0
        [ToggleUI] _PopOverBars ("Pop-Out Over Bars (GTA): the subject is drawn over the letterbox bars", Float) = 1
        _BgExposure ("Background Exposure (EV)", Range(-4, 4)) = 0
        [ToggleUI] _BgHiRec ("Highlight Recovery", Float) = 0
        _BgKeepHi ("Highlight Recovery: Keep Highlights (higher = dimmer lights count as lights too)", Range(0, 1)) = 0.1
        _BgSpacing ("Highlight Recovery: Light Spacing (0 = keep every light, 1 = only the brightest within about 1.6 bokeh widths)", Range(0, 1)) = 0.5
        _BgBoost01 ("Highlight Recovery: Light Boost (x1 -> x32, log; 0.117 = x1.5)", Range(0, 1)) = 0.11699

        [Header(Auto Exposure (metered before every effect))]
        [ToggleUI] _AEOn ("Auto Exposure", Float) = 0
        [IntRange] _AEMeter ("Metering (0 Scene, 1 Subject, 2 Focus Highlights, 3 Depth Matrix)", Range(0, 3)) = 3
        [IntRange] _AEMeterSubj ("Depth Matrix: Meter Subject (0 Auto, 1 Follow Focus, 2 AF Point, 3 Nearest Subject, 4 Whole Frame)", Range(0, 4)) = 0
        _AEMood ("Depth Matrix: Preserve Scene Brightness (0 = every scene to middle grey)", Range(0, 1)) = 0.35
        _AEHiPri ("Depth Matrix: Highlight Priority (1 = pull back clipped highlights, 0 = lift crushed shadows)", Range(0, 1)) = 1
        _AEComp ("Exposure Compensation (EV)", Range(-4, 4)) = 0
        _AEMin ("Lowest Correction (EV)", Range(-8, 0)) = -6
        _AEMax ("Highest Correction (EV)", Range(0, 8)) = 6
        _AEClip ("Highlight Limit (percent of the frame allowed to clip, 100 = off)", Range(0.5, 100)) = 0.5
        [ToggleUI] _AELock ("AE Lock (hold the exposure where it is; Compensation still works)", Float) = 0
        _AESmooth ("Smoothing (seconds to settle on a new reading; 0 = every frame on its own)", Range(0, 1)) = 0.2
        [ToggleUI] _AEMap ("Show AE Map (Depth Matrix zones, roles and weights; camera preview only)", Float) = 0

        [Header(Lens Distortion)]
        _Distortion ("Barrel (+, fisheye-strong at 1) / Pincushion (-)", Range(-1, 1)) = 0
        _DistortionCubic ("Cubic Term (mustache)", Range(-1, 1)) = 0
        [ToggleUI] _AutoFit ("Auto Zoom to Hide Edges", Float) = 1
        _Zoom ("Extra Zoom", Range(0.5, 2)) = 1
        [ToggleUI] _TiltShift ("Tilt-Shift (Focus Tilt and Shift work only while on)", Float) = 0
        _ShiftV ("Vertical Shift (degrees the camera is tilted up, corrected)", Range(-45, 45)) = 0
        _ShiftH ("Horizontal Shift (degrees the camera is turned right, corrected)", Range(-45, 45)) = 0

        [Header(Chromatic Aberration)]
        _CA ("Strength", Range(0, 0.05)) = 0

        [Header(Bloom)]
        [ToggleUI] _BloomOn ("Bloom", Float) = 0
        _BloomIntensity ("Intensity", Range(0, 5)) = 0.4
        _BloomThreshold ("Threshold", Range(0, 4)) = 0.85
        _BloomKnee ("Soft Knee", Range(0, 1)) = 0.5
        _BloomRadius ("Radius", Range(0.001, 0.15)) = 0.03
        _BloomTint ("Tint", Color) = (1, 1, 1, 1)

        [Header(Anamorphic Flare)]
        [ToggleUI] _FlareOn ("Anamorphic Flare", Float) = 0
        _FlareIntensity01 ("Streak Intensity (dial; brightness = dial cubed)", Range(0, 1)) = 0.32711
        _FlareThreshold01 ("Threshold (0 = 25% of white, 0.5 = 100%, 1 = 400%)", Range(0, 1)) = 1
        _FlareLength01 ("Length (0 = 3% of frame width, 1 = 100%, log)", Range(0, 1)) = 0.60466
        [ToggleUI] _FlareNeutral ("Neutral Color (streaks take each light's own color)", Float) = 0
        _FlareHue ("Color Hue (0..1 = 0..360 degrees)", Range(0, 1)) = 0.6
        _FlareSat ("Color Strength", Range(0, 1)) = 0.7
        _FlareAngle01 ("Angle (0 = -90, 0.5 = 0, 1 = +90 degrees; rotates stars too)", Range(0, 1)) = 0.5
        [IntRange] _FlareShape ("Shape (0 anamorphic streak, 1 four-point star, 2 six-point star)", Range(0, 2)) = 0
        _FlareFalloff01 ("Falloff (0 = even, 0.5 = normal, 1 = sharp core)", Range(0, 1)) = 0.5
        _FlareThickness01 ("Thickness (0 = thin, 1 = 3% of frame height)", Range(0, 1)) = 1

        [Header(Color)]
        _WBTemp01 ("White Balance (0 = 2500 K, 0.5 = 6500 K neutral, 1 = 12000 K)", Range(0, 1)) = 0.5
        _WBTint ("Tint (- green / + magenta; 1 = 0.4 stops)", Range(-3, 3)) = 0
        _WBExtraR ("White Balance: extra red (stops)", Range(-6, 6)) = 0
        _WBExtraB ("White Balance: extra blue (stops)", Range(-6, 6)) = 0
        _Contrast ("Contrast (0 = unchanged)", Range(-1, 1)) = 0
        _Saturation ("Saturation (1 = unchanged)", Range(0, 2)) = 1
        _Dehaze ("Dehaze (0 = unchanged, - adds haze)", Range(-1, 1)) = 0
        [ToggleUI] _DehazeTint ("Dehaze: haze in the brightest spot's own color, as Lightroom has it", Float) = 0
        _Vibrance ("Vibrance (0 = unchanged)", Range(-1, 1)) = 0
        _ToneHighlights ("Highlights (0 = unchanged)", Range(-1, 1)) = 0
        _ToneShadows ("Shadows (0 = unchanged)", Range(-1, 1)) = 0
        _ToneWhites ("Whites (0 = unchanged)", Range(-1, 1)) = 0
        _ToneBlacks ("Blacks (0 = unchanged)", Range(-1, 1)) = 0

        [Header(Ambient Occlusion (needs the depth light))]
        [ToggleUI] _AOOn ("Ambient Occlusion", Float) = 0
        _AOStrength ("Strength", Range(0, 2)) = 1
        _AORadius01 ("Radius (0 = 0.05 m, 0.5 = 0.25 m, 1 = 1.25 m)", Range(0, 1)) = 0.5
        _AOHighlights ("Highlight Protection (bright areas keep less AO)", Range(0, 1)) = 0.5
        _AOQualityLevel01 ("Quality (log: 0 = 1x, 1/6 = 2x, 0.5 = 8x, 1 = 64x)", Range(0, 1)) = 0
        [ToggleUI] _AOQualityExt ("Extended Quality (allow above 8x)", Float) = 0
        [IntRange] _AOMethod ("AO Method (0 GTAO, 1 GTAO Hybrid, 2 RMAO, 3 Cone RMAO, 4 MSVO, 5 Scalable AO, 6 SSAO)", Range(0, 6)) = 0
        _AOThickness01 ("Thickness (GTAO Hybrid, RMAO, Cone RMAO) (0 = 5 cm, 0.5 = 25 cm, 1 = 1.25 m)", Range(0, 1)) = 0.5
        _AOBounce ("Color Bounce (GTAO Hybrid, RMAO, Cone RMAO)", Range(0, 1)) = 0.3
        _AOSmooth ("Normal Smoothing (cm, 0 = per face)", Range(0, 6)) = 2
        [ToggleUI] _AOView ("Show AO Only (camera preview)", Float) = 0
        _AOFadeStart ("AO Fade Start (m)", Float) = 30
        _AOFadeEnd ("AO Fade End (m)", Float) = 80

        [Header(Depth of Field (needs the depth light))]
        [ToggleUI] _DofOn ("Depth of Field", Float) = 0
        [ToggleUI] _DofAF ("Autofocus (focus on what is under the AF point)", Float) = 0
        _DofAFX ("AF Point X (0 = left, 1 = right)", Range(0, 1)) = 0.5
        _DofAFY ("AF Point Y (0 = top, 1 = bottom)", Range(0, 1)) = 0.5
        [ToggleUI] _DofAFArea ("Area Autofocus (focus on what fills a circle around the AF point)", Float) = 0
        _DofAFRadius01 ("AF Area Radius (log: 0 = 1%, 0.589 = 10%, 1 = 50% of the frame height)", Range(0, 1)) = 0.58859
        _DofFocus01 ("Manual Focus Distance (log: 0 = 0.1 m, 0.392 = 1.5 m, 1 = 100 m)", Range(0, 1)) = 0.392
        _DofFStop01 ("Aperture (stops: 0 = f/0.25, 0.286 = f/1, 0.498 = f/2.8, 1 = f/32)", Range(0, 1)) = 0.498
        [IntRange] _DofShape ("Bokeh Shape (0 round, 1..6 = 4..9 blades, 7 heart, 8 star, 9 donut, 10 paw, 11 fish)", Range(0, 11)) = 0
        _DofBladeRot01 ("Shape Rotation", Range(0, 1)) = 0
        _DofRoundness ("Blade Roundness (1 = circle)", Range(0, 1)) = 0
        _DofTilt01 ("Focus Tilt (0 = flat, 1 = 88 degrees)", Range(0, 1)) = 0
        _DofTiltDir01 ("Tilt Direction (0 = top farther, 0.25 = right farther, a full turn)", Range(0, 1)) = 0
        _DofCatEye ("Cat Eye (bokeh squeezed toward the corners)", Range(0, 1.6)) = 0
        [ToggleUI] _DofExplode ("Explosive Bokeh (petals pointing out toward the edges)", Float) = 0
        _DofExpStretch01 ("Explosive Stretch", Range(0, 1)) = 0.5
        _DofExpSharp01 ("Explosive Tip Sharpness", Range(0, 1)) = 0.5
        _DofExpGlow01 ("Explosive Tip Glow", Range(0, 2)) = 0.5
        _DofSqueeze01 ("Oval (0 = round, 1 = twice as tall as wide)", Range(0, 1)) = 0
        _DofQualityLevel01 ("DoF Quality (log: 0 = 1x, 0.167 = 2x, 0.667 = 16x, 1 = 64x)", Range(0, 1)) = 0
        [ToggleUI] _DofQualityExt ("DoF Extended Quality (allow above 16x)", Float) = 0
        [ToggleUI] _DofView ("Show Focus (camera preview)", Float) = 0

        [Header(Vignette (post crop))]
        _VigAmount ("Amount (- darken / + lighten)", Range(-1, 1)) = 0
        _VigMidpoint ("Midpoint", Range(0, 1)) = 0.5
        _VigRoundness ("Roundness (- rectangle / + circle)", Range(-1, 1)) = 0
        _VigFeather ("Feather", Range(0, 1)) = 0.5
        _VigHighlights ("Highlights", Range(0, 1)) = 0
        [Enum(Highlight Priority,0,Color Priority,1,Paint Overlay,2)] _VigStyle ("Style", Float) = 0
        _VigColor ("Paint Overlay Color", Color) = (0, 0, 0, 1)

        [Header(Metering (camera preview only and never in photos))]
        [Enum(Off,0,ARRI,1,Rainbow,2)] _FalseColor ("False Color", Float) = 0
        [ToggleUI] _ZebraHigh ("Highlight Zebras", Float) = 0
        [ToggleUI] _ZebraLow ("Shadow Zebras", Float) = 0
        _ZebraHighLevel ("Highlight Zebra Level (signal %)", Range(0, 100)) = 95
        _ZebraLowLevel ("Shadow Zebra Level (signal %)", Range(0, 100)) = 5
        _ZebraWidth ("Zebra Stripe Width (px at 1080p)", Range(2, 30)) = 6
        _ZebraSpeed ("Zebra Crawl Speed", Range(0, 4)) = 1
        _CamExposure ("Camera Exposure Match (stops)", Range(-10, 4)) = 0
        [Header(Reflections (screen space))]
        [ToggleUI] _SSROn ("Screen Space Reflections", Float) = 0
        _SSRStrength ("Strength", Range(0, 1)) = 0.3
        _SSRRough ("Roughness (blur)", Range(0, 1)) = 0.1
        [ToggleUI] _SSRFloorOnly ("Floor Only (surfaces facing up)", Float) = 1
        _SSRProbe ("Probe Fill (reflection probe where rays miss)", Range(0, 1)) = 0.2
        _SSRQuality01 ("Quality (log: 0 = 16 steps, 0.5 = 32, 1 = 64)", Range(0, 1)) = 0.5
        _SSRDist01 ("Max Distance (log: 0 = 1 m, 1 = 75 m)", Range(0, 1)) = 0.90609
        [ToggleUI] _SSRStoch ("Use Stochastic SSR (realistic blur, costs more)", Float) = 1
        _SSRShare ("Shared Rays (0 = 16, 0.5 = 64, 1 = 256)", Range(0, 1)) = 0.5
        [ToggleUI] _SSRView ("Show Reflections Only (camera preview)", Float) = 0
        _Calib ("Neutralize World Grading: which color chart to show, over 8 (set by the app)", Float) = 0
        _FLLevel ("Auto WB at Focus: how bright the light is (set by the app)", Range(0, 1)) = 0
        [HideInInspector] _FL0 ("Its aim, x", Float) = 0
        [HideInInspector] _FL1 ("Its aim, y", Float) = 0
        [HideInInspector] _FL2 ("Its aim, z", Float) = 0
        [HideInInspector] _FL3 ("Its place, x", Float) = 0
        [HideInInspector] _FL4 ("Its place, y", Float) = 0
        [HideInInspector] _FL5 ("Its place, z", Float) = 0
        [HideInInspector] _HideMe ("Hide My Avatar: hidden now (nothing reads it)", Float) = 0
        _WorldFix ("World color correction: strength (set by the app)", Range(0, 1)) = 0
        [HideInInspector] _WF00 ("World correction 0", Float) = 0
        [HideInInspector] _WF01 ("World correction 1", Float) = 0
        [HideInInspector] _WF02 ("World correction 2", Float) = 0
        [HideInInspector] _WF03 ("World correction 3", Float) = 0
        [HideInInspector] _WF04 ("World correction 4", Float) = 0
        [HideInInspector] _WF05 ("World correction 5", Float) = 0
        [HideInInspector] _WF06 ("World correction 6", Float) = 0
        [HideInInspector] _WF07 ("World correction 7", Float) = 0
        [HideInInspector] _WF08 ("World correction 8", Float) = 0
        [HideInInspector] _WF09 ("World correction 9", Float) = 0
        [HideInInspector] _WF10 ("World correction 10", Float) = 0
        [HideInInspector] _WF11 ("World correction 11", Float) = 0
        [HideInInspector] _WF12 ("World correction 12", Float) = 0.0
        [HideInInspector] _WF13 ("World correction 13", Float) = 0.09091
        [HideInInspector] _WF14 ("World correction 14", Float) = 0.18182
        [HideInInspector] _WF15 ("World correction 15", Float) = 0.27273
        [HideInInspector] _WF16 ("World correction 16", Float) = 0.36364
        [HideInInspector] _WF17 ("World correction 17", Float) = 0.45455
        [HideInInspector] _WF18 ("World correction 18", Float) = 0.54545
        [HideInInspector] _WF19 ("World correction 19", Float) = 0.63636
        [HideInInspector] _WF20 ("World correction 20", Float) = 0.72727
        [HideInInspector] _WF21 ("World correction 21", Float) = 0.81818
        [HideInInspector] _WF22 ("World correction 22", Float) = 0.90909
        [HideInInspector] _WF23 ("World correction 23", Float) = 1.0
        [HideInInspector] _WF24 ("World correction 24", Float) = 0.0
        [HideInInspector] _WF25 ("World correction 25", Float) = 0.09091
        [HideInInspector] _WF26 ("World correction 26", Float) = 0.18182
        [HideInInspector] _WF27 ("World correction 27", Float) = 0.27273
        [HideInInspector] _WF28 ("World correction 28", Float) = 0.36364
        [HideInInspector] _WF29 ("World correction 29", Float) = 0.45455
        [HideInInspector] _WF30 ("World correction 30", Float) = 0.54545
        [HideInInspector] _WF31 ("World correction 31", Float) = 0.63636
        [HideInInspector] _WF32 ("World correction 32", Float) = 0.72727
        [HideInInspector] _WF33 ("World correction 33", Float) = 0.81818
        [HideInInspector] _WF34 ("World correction 34", Float) = 0.90909
        [HideInInspector] _WF35 ("World correction 35", Float) = 1.0
        [HideInInspector] _WF36 ("World correction 36", Float) = 0.0
        [HideInInspector] _WF37 ("World correction 37", Float) = 0.09091
        [HideInInspector] _WF38 ("World correction 38", Float) = 0.18182
        [HideInInspector] _WF39 ("World correction 39", Float) = 0.27273
        [HideInInspector] _WF40 ("World correction 40", Float) = 0.36364
        [HideInInspector] _WF41 ("World correction 41", Float) = 0.45455
        [HideInInspector] _WF42 ("World correction 42", Float) = 0.54545
        [HideInInspector] _WF43 ("World correction 43", Float) = 0.63636
        [HideInInspector] _WF44 ("World correction 44", Float) = 0.72727
        [HideInInspector] _WF45 ("World correction 45", Float) = 0.81818
        [HideInInspector] _WF46 ("World correction 46", Float) = 0.90909
        [HideInInspector] _WF47 ("World correction 47", Float) = 1.0
        _HDRPhoto ("HDR Photo: VRChat photos are packed for a high dynamic range DNG (set by the app)", Float) = 0
        _GuideDistortion ("Framing guide: the Distortion that waits for Left Alt (set by the app, camera preview)", Float) = 0
        _GuideMustache ("Framing guide: the same for Mustache", Float) = 0
        _GuideDark ("Framing guide: darken everything outside the outline", Float) = 0
        _GuidePhoto ("Framing guide: the photo size, so it never gets into one", Float) = 0
        _PreCapNote ("PRECAPTURE ON / HDR ON reminders, flashed by the app (camera preview)", Float) = 0
        _PerfOn ("Frame time readout for the app's Performance Monitor (0.5 = shared, 1 = alone)", Range(0, 1)) = 0
    }

    CGINCLUDE
    #include "UnityCG.cginc"

    #define BLOOM_TAPS 48

    // Menu value layout (must match LensFXInstaller.cs):
    //   0 .. OFF_ZONE      -> _ZeroAspect (16:9 default = VRChat camera native, no bars)
    //   OFF_ZONE .. 1      -> _MaxAspect down to 1:1, interpolated in log space
    #define OFF_ZONE 0.02

    sampler2D _GrabTexture;
    // Auto exposure (declared early: the AO and Lens helpers below need them)
    float _AESmooth;
    Texture2D<float4> _LensFXAEMeter;   // the named grab the memory reads (only looked at for the readout's diagnosis)
    float _AEOn, _AEMeter, _AEMeterSubj, _AEMood, _AEHiPri, _AEComp, _AEMin, _AEMax, _AEClip, _AELock, _AEMap;
    // The meter's data in the alpha of the first grab row: 10 exposure bytes (0-9), then with
    // Show AE Map 3 bytes per Depth Matrix zone from AEMAP_X0 (64 zones). Nothing else may use
    // the alpha of these pixels.
    #define AEMAP_X0 16u
    #define AE_DATA_W 208.0
    UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
    float4 _CameraDepthTexture_TexelSize;

    // VRChat globals
    float _VRChatCameraMode;   // 0 normal, 1 VR handheld, 2 desktop handheld, 3 screenshot
    float _VRChatMirrorMode;   // 0 not in mirror

    float _Enabled, _PhotoOnly;
    float _Calib;
    // Is the app reading the gray card (see CardCode) or what's in focus (FocusBit)? The effects stay
    // off for that moment, so the last pass finds them as the world lights them.
    bool FocusRead() { return _Calib * 8.0 > 6.5; }
    bool CardOn() { return abs(_Calib * 8.0 - 5.0) < 0.5 || FocusRead(); }
    bool FxOn() { return !CardOn() && (_PhotoOnly < 0.5 || _VRChatCameraMode > 2.5); }
    float _Letterbox, _Aspect, _PreviewBarOpacity, _FitLensToFrame;
    float _UsePresets, _AspectSelect, _MaxAspect, _ZeroAspect;
    float4 _BarColor;
    float _BarWhite;
    float _BgExposure, _BgKeepHi, _BgSpacing, _BgBoost01, _BgHiRec, _PopOverBars;
    Texture2D<float4> _LensFXCityMax;   // City Lights: local brightness maxima in alpha (see CityMaxEncode); colour: the untouched picture
    SamplerState lensfx_linear_clamp_sampler;

    // ---- Is the picture LensFX reads really this frame's? A grab named "_GrabTexture" in some
    // other shader of the world (Unity's own particle shader has one) shares its name with the
    // unnamed grabs. If that object is in view, LensFX can get what it grabbed, from before the
    // players were drawn, and would paint them away. So the Mark pass first puts three faint
    // coloured pixels in a corner (row 0, pixels 0-2): a grab without them isn't LensFX's own.
    // Then every pass that needs the unnamed grabs stays out, and the Rescue pass draws what it can
    // from the named grab _LensFXAEMeter: everything but Depth of Field, flare, Reflections
    // and Highlight Recovery. If that isn't this view's either (a mirror in the shot takes it), nothing is
    // drawn but the bars.
    #define MARK_LEVEL 0.05
    static int gPic = 0;                // where the picture is read: 0 unnamed grab, 1 _LensFXCityMax, 2 _LensFXAEMeter
    float4 PicFrom(int pic, float2 uv)
    {
        float4 c;
        if (pic == 0) c = tex2Dlod(_GrabTexture, float4(uv, 0, 0));
        else if (pic == 1) c = _LensFXCityMax.SampleLevel(lensfx_linear_clamp_sampler, uv, 0);
        else c = _LensFXAEMeter.SampleLevel(lensfx_linear_clamp_sampler, uv, 0);
        return c;
    }
    float4 PicTap(float2 uv) { return PicFrom(gPic, uv); }
    float3 MarkColor(float2 uv)
    {
        float k = floor(uv.x * _ScreenParams.x);
        return MARK_LEVEL * float3(k < 0.5 ? 1.0 : 0.0, abs(k - 1.0) < 0.5 ? 1.0 : 0.0, k > 1.5 ? 1.0 : 0.0);
    }
    bool MarkPixel(float2 uv)
    {
        float2 px = floor(uv * _ScreenParams.xy);
        return px.y < 0.5 && px.x < 2.5;
    }
    bool MarkIn(int pic)
    {
        float off = 0.0;
        [unroll]
        for (int k = 0; k < 3; k++)
        {
            float2 at = float2(k + 0.5, 0.5) / _ScreenParams.xy;
            float3 d = abs(PicFrom(pic, at).rgb - MarkColor(at));
            off = max(off, max(d.r, max(d.g, d.b)));
        }
        bool size = true;
        if (pic == 2)
        {
            uint w = 0u, h = 0u;
            _LensFXAEMeter.GetDimensions(w, h);
            size = w == (uint)round(_ScreenParams.x) && h == (uint)round(_ScreenParams.y);
        }
        return size && off < 0.3 * MARK_LEVEL;          // (false too if a pixel isn't a number)
    }

    // ---- Before / After: the middle half of the picture twice, side by side: left with LensFX,
    // right as VRChat drew it. Left, right and upright are the photo's: with the camera on its
    // side or upside down everything turns along in quarter turns, like the Backdrop.
    // The untouched picture is the colour in the named grab _LensFXCityMax. If a mirror in the shot
    // took that grab, the Lens pass parks the untouched middle in the two outer quarters, which nobody gets to see,
    // and the passes after it leave those alone. That copy already has the Reflections and the
    // Backdrop cut-out in it, so both stay off then (SideBlocks) and the app is told.
    float _SideBySide, _SideLine, _SideLabels, _CamExposure;
    float _SSROn, _BackdropOn, _BackdropIndex, _BackdropBlur, _BackdropCount, _BackdropFrontA, _BackdropFrontB;
    bool HDRPhotoOn();
    bool SideOn() { return _SideBySide > 0.5 && _VRChatCameraMode > 0.5 && FxOn() && _Calib <= 0.05 && !HDRPhotoOn(); }
    bool SideWantsNamed() { return _SSROn > 0.5 || (_BackdropOn > 0.5 && _BackdropCount > 0.5); }
    // Does _LensFXCityMax hold this moment's picture? A photo drawn right after the preview finds
    // the preview's: good enough only where the parked copy wouldn't do.
    bool SideNamed()
    {
        uint w = 0u, h = 0u;
        _LensFXCityMax.GetDimensions(w, h);
        float off = 0.0;
        [unroll]
        for (int k = 0; k < 3; k++)
        {
            float3 d = abs(_LensFXCityMax.Load(int3(k, 0, 0)).rgb - MARK_LEVEL * float3(k == 0, k == 1, k == 2));
            off = max(off, max(d.r, max(d.g, d.b)));
        }
        bool size = w == (uint)round(_ScreenParams.x) && h == (uint)round(_ScreenParams.y);
        bool shape = h > 0u && abs((float)w * _ScreenParams.y / (max((float)h, 1.0) * _ScreenParams.x) - 1.0) < 0.01;
        return off < 0.3 * MARK_LEVEL && (size || (shape && SideWantsNamed()));
    }
    bool SideBlocks()
    {
        bool b = false;
        [branch] if (SideOn()) b = !SideNamed();
        return b;
    }
    static float gSideN = 1.0, gSideQ = 0.0, gSideMid = 1.0;   // the picture's width, a quarter and half of it (whole pixels)
    static float2 gSideUp = float2(0.0, 1.0);                  // the photo's up, on the screen (y up)
    static bool gSideTall = false, gSideRev = false, gSideNamed = false;
    static float2 gKeepLo = float2(0.0, 0.0), gKeepHi = float2(1.0, 1.0);   // where SampleGrab may look
    void SideInit(float upPic)
    {
        float2 up = float2(UNITY_MATRIX_V._m01, UNITY_MATRIX_V._m11);        // the world's up in the picture
        float2 u = float2(0.0, 1.0);
        if (abs(up.x) > abs(up.y) && abs(up.x) > 0.35) u = float2(up.x > 0.0 ? 1.0 : -1.0, 0.0);
        else if (up.y < -0.35) u = float2(0.0, -1.0);
        gSideUp = u;
        gSideTall = abs(u.x) > 0.5;
        gSideRev = (gSideTall ? -u.x * upPic : u.y) < 0.0;
        gSideN = gSideTall ? _ScreenParams.y : _ScreenParams.x;
        gSideQ = round(gSideN * 0.25);
        gSideMid = floor(gSideN * 0.5);
        gSideNamed = SideNamed();
    }
    // Which pixel across the photo, from its left; and uv moved that way by whole pixels
    float SidePos(float2 uv)
    {
        float t = floor((gSideTall ? uv.y : uv.x) * gSideN);
        return gSideRev ? gSideN - 1.0 - t : t;
    }
    float2 SideMove(float2 uv, float by)
    {
        float d = (gSideRev ? -by : by) / gSideN;
        return uv + (gSideTall ? float2(0.0, d) : float2(d, 0.0));
    }
    // After the Lens pass: is this pixel one of the parked ones? If any are, SampleGrab stays out of them.
    bool SideParked(float2 uv, float upPic)
    {
        bool parked = false;
        [branch]
        if (SideOn())
        {
            SideInit(upPic);
            if (!gSideNamed)
            {
                float t = SidePos(uv);
                parked = t < gSideQ || t >= gSideQ + gSideMid;
                float2 k = float2(gSideQ + 0.5, gSideQ + gSideMid - 0.5) / gSideN;
                if (gSideRev) k = 1.0 - k.yx;
                gKeepLo = gSideTall ? float2(0.0, k.x) : float2(k.x, 0.0);
                gKeepHi = gSideTall ? float2(1.0, k.y) : float2(k.y, 1.0);
            }
        }
        return parked;
    }
    // (MarkIn's three pixels show what's beside them)
    float2 PastMarks(float2 uv) { return float2(uv.x, max(uv.y, uv.x < 4.0 / _ScreenParams.x ? 1.5 / _ScreenParams.y : 0.0)); }
    // The untouched picture at uv, for the Lens and Rescue passes
    float3 SideBefore(float2 uv) { return PicFrom(gSideNamed || gPic == 2 ? 1 : 0, PastMarks(uv)).rgb; }

    // The divider, and "LensFX Grabpass" / "VRC Default" at the bottom of their halves: white, on dark plates. The
    // letters are a small distance field (Inter SemiBold), 4 values to a number; 128 = the outline.
    static const uint SIDE_FONT[1825] = {       // 292 x 25: "LensFX Grabpass" (the first 172), "VRC Default"
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x06040000u, 0x00000003u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x0C000000u, 0x10141414u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x14141410u, 0x14141414u, 0x12111414u,
        0x0E141414u, 0x00000000u, 0x14141410u, 0x00000010u, 0x00000000u, 0x170E0100u, 0x0F171C1Cu, 0x00000002u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x12040000u, 0x07131414u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x140B0000u, 0x06131414u, 0x00000000u, 0x14141205u,
        0x14140F14u, 0x14141414u, 0x00030D13u, 0x00000000u, 0x180F0200u, 0x0E171C1Cu, 0x00000001u, 0x00000000u,
        0x14141000u, 0x14141414u, 0x00000810u, 0x00000000u, 0x00000000u, 0x00000000u, 0x01000000u, 0x312F2616u,
        0x0011242Du, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x1414140Fu, 0x0000000Du,
        0x00000000u, 0x00000000u, 0x32150000u, 0x393E3E3Eu, 0x00000021u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x21000000u, 0x3E3E3E39u, 0x3E3E3E3Eu,
        0x3B3A3E3Eu, 0x353E3E3Eu, 0x2100001Bu, 0x3E3E3E39u, 0x00001F38u, 0x00000000u, 0x41372815u, 0x37414646u,
        0x00001629u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x3B260600u, 0x2B3D3E3Eu, 0x0000000Cu,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x3E301300u, 0x2A3C3E3Eu, 0x0900000Au,
        0x3E3E3C28u, 0x3E3E373Eu, 0x3E3E3E3Eu, 0x1A2B373Du, 0x00000004u, 0x42382916u, 0x37414646u, 0x00001528u,
        0x00000000u, 0x3E3E3921u, 0x3E3E3E3Eu, 0x1223313Au, 0x00000000u, 0x00000000u, 0x00000000u, 0x21030000u,
        0x5B584E3Bu, 0x0D314B57u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x1D000000u, 0x3E3E3E37u,
        0x14121833u, 0x00071314u, 0x00000000u, 0x4F280000u, 0x5B696967u, 0x00000E37u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x370E0000u, 0x6969695Bu,
        0x69696969u, 0x605D6969u, 0x57696969u, 0x3B181235u, 0x6969695Cu, 0x000C355Au, 0x1F020000u, 0x6B5F4E39u,
        0x606B7171u, 0x03203A4Fu, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x603E1600u, 0x46646969u,
        0x0000001Eu, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x674D2500u, 0x44636969u,
        0x1B00001Cu, 0x69696242u, 0x69675867u, 0x69696969u, 0x3F536067u, 0x21040926u, 0x6B604F3Au, 0x5F6B7171u,
        0x021F394Eu, 0x0E000000u, 0x69695B37u, 0x68696969u, 0x374A5963u, 0x0000031Fu, 0x00000000u, 0x00000000u,
        0x3F1D0000u, 0x8683755Du, 0x18426981u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x32090000u,
        0x68696958u, 0x3E3B3151u, 0x0C2B3D3Eu, 0x00000000u, 0x562C0100u, 0x668D9581u, 0x0000113Cu, 0x00000000u,
        0x04010000u, 0x00000003u, 0x00000000u, 0x03000000u, 0x00000004u, 0x00000000u, 0x02040300u, 0x3C110000u,
        0x96968D66u, 0x96969696u, 0x67698F96u, 0x70909587u, 0x53302A4Du, 0x80939376u, 0x000D365Du, 0x3E1F0000u,
        0x9588735Bu, 0x88959C9Du, 0x1F3F5B74u, 0x00000001u, 0x02040100u, 0x00000000u, 0x00000404u, 0x6F441900u,
        0x4C779491u, 0x00010621u, 0x00000000u, 0x00000000u, 0x00010402u, 0x00000000u, 0x03000000u, 0x00000104u,
        0x00000000u, 0x04030000u, 0x00000001u, 0x00000000u, 0x00030401u, 0x00000000u, 0x00000000u, 0x79502700u,
        0x537B9593u, 0x2901022Bu, 0x93957A51u, 0x95815E79u, 0x96969696u, 0x62798A93u, 0x40212445u, 0x9689755Cu,
        0x88959C9Du, 0x1E3E5A73u, 0x11000000u, 0x968D663Cu, 0x95969696u, 0x5A71828Eu, 0x0001213Fu, 0x03000000u,
        0x00000104u, 0x56300900u, 0xA0A59A7Bu, 0x143D6690u, 0x02040300u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x360E0000u, 0x83968A61u, 0x69604259u, 0x1E466469u, 0x00000000u, 0x562C0100u, 0x6693AA82u, 0x0000113Cu,
        0x00000000u, 0x2E2B2213u, 0x0618252Du, 0x29281D04u, 0x2E262429u, 0x091C292Eu, 0x1A080000u, 0x2C2E2D26u,
        0x3C151725u, 0x9DAF9366u, 0x9B9B9B9Bu, 0x5369919Bu, 0x89A89773u, 0x6B484164u, 0x6A8EA88Fu, 0x00002447u,
        0x5A381400u, 0xA2A7977Au, 0xA7A19A9Au, 0x385B7B98u, 0x29292922u, 0x2C2E2B25u, 0x2A20121Cu, 0x1F292E2Eu,
        0x6F441A10u, 0x4C77A39Bu, 0x202B2E2Fu, 0x2716000Fu, 0x23282929u, 0x202B2E2Cu, 0x0000000Fu, 0x2E271C0Bu,
        0x15232B2Eu, 0x0C000002u, 0x2E2E281Du, 0x0014232Bu, 0x22140000u, 0x282E2E2Bu, 0x00000C1Du, 0x00000000u,
        0x6B431B00u, 0x6089AB94u, 0x360E1038u, 0x95AB885Fu, 0xAB825A6Cu, 0x9B9B9BA3u, 0x819EA69Fu, 0x5D3B3A5Fu,
        0xA1A7997Cu, 0xA7A19A9Au, 0x36597A97u, 0x11000011u, 0xAF93663Cu, 0x9E9E9EA0u, 0x7C96A5A3u, 0x00193C5Du,
        0x2D261908u, 0x12212B2Eu, 0x653D2511u, 0x7C8FAA8Fu, 0x1C335B7Au, 0x2D2E2D26u, 0x09061825u, 0x29292920u,
        0x240F0E23u, 0x38292929u, 0x85AA8E61u, 0x916F4659u, 0x2C4C7794u, 0x0000001Au, 0x562C0100u, 0x6693AA82u,
        0x0000113Cu, 0x23070000u, 0x59554A3Au, 0x2B3F4E57u, 0x54523E1Fu, 0x584E4B54u, 0x2D435258u, 0x412D1311u,
        0x5659574Fu, 0x3C293D4Du, 0x84AA9366u, 0x6F6F6F6Fu, 0x43606F6Fu, 0xA0A17F5Bu, 0x835F587Cu, 0x52769AA4u,
        0x00000C2Fu, 0x734E2802u, 0x7B92A997u, 0x917A6E6Eu, 0x4D7397A9u, 0x54545344u, 0x5459544Cu, 0x5448373Cu,
        0x47535859u, 0x6F442435u, 0x5377A39Bu, 0x48555956u, 0x4F341F34u, 0x4A505454u, 0x48555956u, 0x18041B34u,
        0x58514430u, 0x3B4C5559u, 0x31190B25u, 0x59585144u, 0x233A4B55u, 0x4B3A240Fu, 0x52585955u, 0x00173144u,
        0x00000000u, 0x5D350D00u, 0x6E97AA85u, 0x441C1E46u, 0x86AA956Cu, 0xAA82575Eu, 0x6F6F7293u, 0x9AA98D77u,
        0x76514B73u, 0x7A90A89Au, 0x917A6E6Eu, 0x4A7095A9u, 0x11000023u, 0xAA93663Cu, 0x74717284u, 0x9AA6907Eu,
        0x162E5378u, 0x574F412Cu, 0x38495559u, 0x6A554B31u, 0x5F7EA796u, 0x40334D5Du, 0x5759574Fu, 0x242A3F4Eu,
        0x54545344u, 0x4A2C2949u, 0x47535454u, 0x85AA8E61u, 0x9B6F555Bu, 0x515777A3u, 0x0000173Bu, 0x562C0100u,
        0x6693AA82u, 0x0000113Cu, 0x43250500u, 0x857F725Eu, 0x4C657782u, 0x80765034u, 0x8275697Eu, 0x4D677B84u,
        0x674F322Du, 0x81858278u, 0x3F496276u, 0x82AA9366u, 0x44444458u, 0x2C3E4444u, 0xA88A6643u, 0x9B756E93u,
        0x3B5D81A3u, 0x00000017u, 0x88603910u, 0x567296A9u, 0x72544445u, 0x5C85A397u, 0x7C807A58u, 0x73857E6Du,
        0x7D705B50u, 0x6E7D8484u, 0x6F443C58u, 0x7078A39Bu, 0x6E7E8580u, 0x6C433A57u, 0x6F717F7Fu, 0x6E7E8580u,
        0x37213A57u, 0x837A6A53u, 0x60748085u, 0x54382945u, 0x85837B6Bu, 0x435E7380u, 0x735F452Du, 0x7B83857Fu,
        0x1536536Au, 0x00000000u, 0x4E260000u, 0x7CA49F76u, 0x51292B54u, 0x78A1A37Au, 0xAA825650u, 0x44486693u,
        0xA79B7251u, 0x8B63567Fu, 0x547093AAu, 0x73554545u, 0x5982A598u, 0x11000730u, 0xAA93663Cu, 0x49475882u,
        0xA98F6E56u, 0x313E668Eu, 0x8278664Eu, 0x5D717F85u, 0x807E6448u, 0x8086A898u, 0x664F5A7Bu, 0x81858278u,
        0x374B6476u, 0x7D807A58u, 0x6238365Fu, 0x5679807Eu, 0x85AA8E61u, 0x9D817A63u, 0x727F84A4u, 0x0000214Bu,
        0x562C0100u, 0x6693AA82u, 0x0000113Cu, 0x61401D00u, 0x9E9F9980u, 0x6B899D9Fu, 0xA27D514Bu, 0xA1987F90u,
        0x688AA2A6u, 0x8C6D4A44u, 0x9E9B9D9Eu, 0x4965859Cu, 0x82AA9366u, 0x33333756u, 0x14273233u, 0x96724E2Bu,
        0xA68B82A4u, 0x2246698Du, 0x00000000u, 0x976D441Bu, 0x375B82A8u, 0x5E392925u, 0x627D807Cu, 0x8BA4855Au,
        0x779E9F89u, 0x9F967D60u, 0x94A09D9Du, 0x6F475778u, 0x917FA39Bu, 0x94A4A29Du, 0x6F475676u, 0x917D9E9Au,
        0x94A4A29Du, 0x523A5676u, 0x9E9F8F73u, 0x829A9F9Du, 0x73514162u, 0x9B9C9F90u, 0x5F80999Eu, 0x99816145u,
        0x9F9C9B9Eu, 0x2A4F7290u, 0x00000003u, 0x40180000u, 0x8AAB9168u, 0x5F363961u, 0x6A93AA88u, 0xAA825644u,
        0x273C6693u, 0xAB966940u, 0x9A705B82u, 0x35587FA6u, 0x5F391D1Cu, 0x60828882u, 0x11000C36u, 0xAA93663Cu,
        0x202E5682u, 0xA17A5332u, 0x4D4B749Du, 0x9E9D8A6Du, 0x7E989F9Eu, 0x9F92665Fu, 0x9FA0B3A8u, 0x8B6D5F88u,
        0x9F9D9E9Eu, 0x4768889Du, 0x8DA58559u, 0x64393661u, 0x5782A490u, 0x85AA8E61u, 0xAB9F8564u, 0x779BA0B0u,
        0x0000214Cu, 0x562C0100u, 0x6693AA82u, 0x0000113Cu, 0x7C563009u, 0x78839B9Du, 0x86A3937Du, 0xA67D5360u,
        0x7F838D93u, 0x7CA3A78Du, 0xA5845B53u, 0x7E737B95u, 0x557B9998u, 0x82AA9366u, 0x5C5C5C60u, 0x1C41595Cu,
        0x7D5A3714u, 0x989E9A9Fu, 0x0B2E5174u, 0x00000000u, 0xA1764C22u, 0x2B4C75A0u, 0x534C4B3Eu, 0x515B5B5Au,
        0x95AA8559u, 0x75838691u, 0x879F9574u, 0xA68B7877u, 0x6F4D6A92u, 0x888FA79Bu, 0xAA96817Cu, 0x6F4F6C92u,
        0x888EA49Bu, 0xAA96817Cu, 0x684D6C92u, 0x7A8EA08Cu, 0x9DA08375u, 0x8B635177u, 0x73788FA7u, 0x73959C82u,
        0xA09C7456u, 0x8D777483u, 0x3962889Eu, 0x0000000Fu, 0x320A0000u, 0x98A8825Au, 0x6B43476Fu, 0x5B84A995u,
        0xAA82563Au, 0x48496693u, 0xA79B7353u, 0xA3795C7Fu, 0x2149739Du, 0x4B290200u, 0x4F5C5C5Bu, 0x1100062Du,
        0xAA93663Cu, 0x072C5682u, 0x986D441Bu, 0x64557DA6u, 0x7C91A389u, 0x9B9D8478u, 0x7E7C6778u, 0x7D85A798u,
        0x9F866879u, 0x7F757D94u, 0x567EA39Bu, 0x8EAA8559u, 0x64393661u, 0x5782A990u, 0x85AA8E61u, 0x9D7F7863u,
        0x717D82A4u, 0x0000214Au, 0x562C0100u, 0x6693AA82u, 0x0000113Cu, 0x90673E15u, 0x566181A4u, 0x999E785Bu,
        0xA87D5770u, 0x555C799Eu, 0x87AB936Cu, 0xA98D615Cu, 0x5F556387u, 0x536D777Au, 0x8EAC9366u, 0x88888888u,
        0x244E7788u, 0x66432005u, 0x81A7AE8Au, 0x00173B5Eu, 0x00000000u, 0xA57A4F25u, 0x30456F9Cu, 0x77777456u,
        0x64777777u, 0x9BAD855Au, 0x5B585E76u, 0x677E786Du, 0x9F755855u, 0x6F51739Eu, 0x678BAE9Bu, 0x9E785A52u,
        0x6F577CA4u, 0x678BAE9Bu, 0x9E785A52u, 0x66577CA4u, 0x58717E75u, 0xA8926955u, 0x95695881u, 0x555E7FA7u,
        0x69757B64u, 0x97A67C58u, 0x7257586Eu, 0x385D717Au, 0x0000000Fu, 0x24000000u, 0xA59D744Cu, 0x7950557Du,
        0x4E769FA2u, 0xAA825633u, 0x72717494u, 0x99A98F7Au, 0xA77D5972u, 0x18426D99u, 0x28100000u, 0x2B313131u,
        0x11000014u, 0xAA93663Cu, 0x032C5682u, 0x93673D13u, 0x765C81A9u, 0x5A739A9Eu, 0xA5866356u, 0x6A53628Au,
        0x587DA796u, 0x7C736151u, 0x63545B76u, 0x5E89A98Au, 0x8EAA8559u, 0x64393661u, 0x5782A990u, 0x85AA8E61u,
        0x9B6F535Bu, 0x4F5677A3u, 0x00001639u, 0x562C0100u, 0x6693AA82u, 0x0000113Cu, 0x9C71471Du, 0x74747C9Fu,
        0xA3957874u, 0xA77D5B7Au, 0x37426B97u, 0x8AAA895Eu, 0xA8865D5Eu, 0x6D768299u, 0x434D5C67u, 0xA3B29366u,
        0xA1A1A1A1u, 0x244E7A9Du, 0x6E4B280Au, 0x8CAAAC91u, 0x00224568u, 0x00000000u, 0xA57A4F25u, 0x31456F9Bu,
        0x9F9E8559u, 0x6994A29Fu, 0x8FAA855Au, 0x382E3D63u, 0x6C675C4Cu, 0xA4837671u, 0x6F5174A1u, 0x527BA59Bu,
        0x91673F2Fu, 0x6F5D86AAu, 0x527BA59Bu, 0x91673F2Fu, 0x485B86AAu, 0x6F6B6457u, 0xAA987D74u, 0x8D645882u,
        0x757F94A9u, 0x4A59666Cu, 0xA39E764Eu, 0x6A717A89u, 0x24415361u, 0x00000001u, 0x15000000u, 0xAA8E653Du,
        0x875E628Bu, 0x406891A9u, 0xAC82562Fu, 0x9D9D9DA5u, 0x7F9BA8A4u, 0xA77D535Du, 0x18426C99u, 0x28100000u,
        0x2B313131u, 0x11000014u, 0xAA93663Cu, 0x032C5682u, 0x93673D13u, 0x816181A8u, 0x747690A6u, 0xA37F7474u,
        0x69496995u, 0x517DA796u, 0x62544331u, 0x7A736E6Au, 0x5E8BAC91u, 0x8EAA8559u, 0x64393661u, 0x5782A990u,
        0x85AA8E61u, 0x9B6F4659u, 0x2A4C77A3u, 0x00000018u, 0x562C0100u, 0x6693AA82u, 0x0000113Cu, 0xA1754B20u,
        0x9A9A9AA8u, 0xA19E9A9Au, 0xA77D5C7Du, 0x323E6996u, 0x8BAA885Cu, 0x8D704E5Eu, 0x989EA19Fu, 0x4A637C8Du,
        0x87AA9366u, 0x7A7A7A7Au, 0x234D717Au, 0x8763411Eu, 0xA29A92A4u, 0x173A5D80u, 0x00000000u, 0xA1774C22u,
        0x344C75A0u, 0x88887F59u, 0x6996A98Cu, 0x8EAA855Au, 0x40203661u, 0x958C7A60u, 0xA7969898u, 0x6F5174A1u,
        0x4A75A19Bu, 0x8B603623u, 0x6F608AABu, 0x4A75A19Bu, 0x8B603623u, 0x575E8AABu, 0x97948873u, 0xAB9E9798u,
        0x76545682u, 0x9DA0A092u, 0x5D788B96u, 0x9A836348u, 0x929A9FA1u, 0x2D506D84u, 0x00000008u, 0x07000000u,
        0xA680572Fu, 0x936A6E98u, 0x315A82A7u, 0xAB82562Cu, 0x9390909Du, 0x5F7A9CABu, 0xA4794F43u, 0x2049729Du,
        0x4B290200u, 0x4F5C5C5Bu, 0x1100062Du, 0xAA93663Cu, 0x072C5682u, 0x986D441Bu, 0x86617DA6u, 0x9A9A9FACu,
        0xA39A9A9Au, 0x694A6C97u, 0x517DA796u, 0x856E5135u, 0x97989792u, 0x5E8BAD9Au, 0x8EAA8559u, 0x64393661u,
        0x5782A990u, 0x85AA8E61u, 0x9B6F4659u, 0x214C77A3u, 0x00000000u, 0x562C0100u, 0x6693AA82u, 0x19191D3Cu,
        0xA0744A24u, 0x7D7D809Du, 0x7D7D7D7Du, 0xA77D5B74u, 0x323E6996u, 0x8BAA885Cu, 0x6853415Eu, 0x968C8278u,
        0x597FA0A5u, 0x82AA9366u, 0x4E4E4E5Au, 0x1F394D4Eu, 0x9F7C5936u, 0xA6857B9Eu, 0x2F527599u, 0x0000000Cu,
        0x986E451Bu, 0x3A5A82A7u, 0x625C5B4Au, 0x6792A781u, 0x8EAA855Au, 0x552D3661u, 0x8A9E9C7Bu, 0x9E797980u,
        0x6F5174A1u, 0x4D77A29Bu, 0x8D623826u, 0x6F5F89ABu, 0x4D77A29Bu, 0x8D623826u, 0x6F6089ABu, 0x8290A293u,
        0xA990767Bu, 0x57425682u, 0x8D847A6Bu, 0x789BA799u, 0x73614B51u, 0x9F92887Fu, 0x3F678CA6u, 0x00000017u,
        0x00000000u, 0x9A714921u, 0x9F767AA3u, 0x244B749Du, 0xAA82562Cu, 0x72646C93u, 0x5F85A798u, 0x9A71473Bu,
        0x34587FA6u, 0x60391D1Cu, 0x60828882u, 0x11000C36u, 0xAA93663Cu, 0x212E5682u, 0xA27A5433u, 0x855E739Du,
        0x7D7D8FA8u, 0x7D7D7D7Du, 0x694A687Cu, 0x517DA796u, 0xA38D6842u, 0x767C8494u, 0x5E8BAA89u, 0x8EAA8559u,
        0x653B3761u, 0x5782A991u, 0x85AA8E61u, 0x9B6F4659u, 0x234C77A3u, 0x00000007u, 0x562C0100u, 0x6693AA82u,
        0x44444448u, 0x986E4B44u, 0x525A79A1u, 0x656B6354u, 0xA77D555Eu, 0x323E6996u, 0x8BAA885Cu, 0x6E66595Fu,
        0x6E615B69u, 0x628DAB8Eu, 0x82AA9366u, 0x24243056u, 0x2C1B2324u, 0xA695714Fu, 0x926E6488u, 0x476A8EA9u,
        0x00000124u, 0x89613911u, 0x567295AAu, 0x6C514746u, 0x5E87A890u, 0x8EAA8559u, 0x5E343661u, 0x6588A789u,
        0x9E735656u, 0x6F5174A1u, 0x5A81A99Bu, 0x966D493Du, 0x6F5B82A8u, 0x5A81A99Bu, 0x966D493Du, 0x7C5F82A8u,
        0x586E95A4u, 0xA9916754u, 0x675D5982u, 0x635B656Fu, 0x85AA9573u, 0x6F6B635Fu, 0x80685E5Du, 0x48729DA5u,
        0x0000001Du, 0x00000000u, 0x8B623A13u, 0xA58186A7u, 0x183E658Fu, 0xAA82562Cu, 0x5D456693u, 0x739AA683u,
        0x8B633F4Eu, 0x546F92AAu, 0x73564544u, 0x5981A598u, 0x11000730u, 0xAA93663Cu, 0x4A475882u, 0xA98F6E56u,
        0x7E56658Du, 0x556A93A4u, 0x69695752u, 0x69455763u, 0x517DA796u, 0x9C9E744Au, 0x60535B75u, 0x5E8BAA89u,
        0x90AA8559u, 0x6C494466u, 0x5782AA96u, 0x85AA8E61u, 0x9B6F4659u, 0x3C4E77A3u, 0x00000A2Au, 0x562C0100u,
        0x7293AA82u, 0x6F6F6F6Fu, 0x8962646Fu, 0x606F8DA5u, 0x8A927963u, 0xA77D5871u, 0x323E6996u, 0x8BAA885Cu,
        0x978B6B5Fu, 0x6A5D6480u, 0x608AA98Bu, 0x82AA9366u, 0x00052C56u, 0x44220500u, 0x93A78B67u, 0x7A574D6Fu,
        0x5F83A49Eu, 0x0000193Cu, 0x744F2902u, 0x7B92A998u, 0x8C776D6Fu, 0x4F759AA6u, 0x8EAA8559u, 0x5F353661u,
        0x6588A88Au, 0xA785675Au, 0x6F5174A1u, 0x7592AD9Bu, 0xA6856A64u, 0x6F53759Du, 0x7592AE9Bu, 0xA6856A64u,
        0x7C5A759Du, 0x5B6E95A5u, 0xAB9C7A61u, 0x8F725C82u, 0x5E617A96u, 0x82A7936Fu, 0x8D958164u, 0x7D625D6Du,
        0x466F9AA3u, 0x0000001Cu, 0x00000000u, 0x7D542C04u, 0xA48C92A3u, 0x0F2F5780u, 0xAA82562Cu, 0x493E6693u,
        0x88A9956Eu, 0x76524162u, 0x7990A89Au, 0x927B6E6Eu, 0x496F94A8u, 0x11000022u, 0xAA93663Cu, 0x74717284u,
        0x9AA6917Eu, 0x70495377u, 0x6781A197u, 0x9186695Fu, 0x69476483u, 0x517DA796u, 0x9C9F744Au, 0x745F5C74u,
        0x5E8BAE96u, 0x9FA77E55u, 0x836D6A7Eu, 0x5782AA9Au, 0x85AA8E61u, 0x9A6E4659u, 0x63667CA4u, 0x00001C44u,
        0x562C0100u, 0x9BA3AB82u, 0x9B9B9B9Bu, 0x72546F94u, 0x8B95A293u, 0x87A19B8Du, 0xA77D5463u, 0x323E6996u,
        0x8BAA885Cu, 0xA0825D5Eu, 0x90888D9Eu, 0x55789AA1u, 0x82AA9366u, 0x00012C56u, 0x5D3A1700u, 0x7A9EA280u,
        0x623F3557u, 0x779BA686u, 0x000D3154u, 0x5B3A1600u, 0xA2A7987Bu, 0xA6A0999Au, 0x3F5D7E9Bu, 0x8EAA8559u,
        0x562E3661u, 0x8B9FA17Eu, 0x9B8C8D86u, 0x6F5174A0u, 0x9486A19Bu, 0xA5A3938Fu, 0x6F4B6387u, 0x9487A39Bu,
        0xA5A3938Fu, 0x714E6387u, 0x8690A598u, 0xA8908F8Au, 0x89645882u, 0x898B9AA3u, 0x7194A393u, 0xA3977457u,
        0x9B8B8992u, 0x3B6186A1u, 0x00000013u, 0x00000000u, 0x6E461E00u, 0x9AA2A497u, 0x08214972u, 0xAA82562Cu,
        0x353C6693u, 0x9DA5805Au, 0x5D3F5177u, 0xA1A7997Cu, 0xA6A19A9Au, 0x35577896u, 0x11000010u, 0xAF93663Cu,
        0x9E9E9EA0u, 0x7B96A4A3u, 0x5C383C5Du, 0x909F9D7Fu, 0x9AA1918Bu, 0x6942557Au, 0x517DA796u, 0xA6916A43u,
        0x90888794u, 0x5E8BA88Cu, 0xAC946F4Bu, 0x8C9595A1u, 0x5782A88Du, 0x85AA8E61u, 0x8F674259u, 0x799099A9u,
        0x0000264Fu, 0x562C0100u, 0x96969581u, 0x96969696u, 0x56486F91u, 0x9B968872u, 0x6881939Au, 0x957C514Bu,
        0x323E698Fu, 0x8896865Cu, 0x7F65495Eu, 0x989B9A91u, 0x465D788Cu, 0x81958D66u, 0x00012C56u, 0x75502900u,
        0x6285968Eu, 0x4A271D3Fu, 0x8A958F6Du, 0x001C456Bu, 0x3F200000u, 0x9588745Bu, 0x8A979D9Cu, 0x33415E77u,
        0x8A968359u, 0x44223661u, 0x9B958265u, 0x90788B98u, 0x6F517493u, 0x84789391u, 0x84969C97u, 0x6F454A69u,
        0x847BA39Bu, 0x84969C97u, 0x5B3B4A69u, 0x999A907Au, 0x95887B91u, 0x6A4D5681u, 0x9B9A9484u, 0x58738997u,
        0x8C765A41u, 0x929A9B98u, 0x274A6881u, 0x00000002u, 0x00000000u, 0x60381000u, 0x8A969687u, 0x04133B63u,
        0x9581562Cu, 0x253C668Du, 0x958F6C46u, 0x403F6587u, 0x9689765Du, 0x86959C9Du, 0x1C3C5972u, 0x11000000u,
        0x968D663Cu, 0x94969696u, 0x5A70818Eu, 0x4321213Fu, 0x998E7B61u, 0x798D989Cu, 0x693F3E5Eu, 0x517C958Fu,
        0x8D745537u, 0x7F939A9Au, 0x5E889582u, 0x8E76583Fu, 0x748B9999u, 0x57819588u, 0x83968A61u, 0x75543959u,
        0x8098998Eu, 0x00032D57u, 0x4F280000u, 0x69696967u, 0x69696969u, 0x363E6069u, 0x716C604Eu, 0x475B6970u,
        0x69664A31u, 0x2E3A5D69u, 0x69696853u, 0x5A443655u, 0x6D716F68u, 0x383D5364u, 0x6769695Bu, 0x0000284Fu,
        0x674F2800u, 0x49656969u, 0x320F0527u, 0x69696855u, 0x001B4363u, 0x1F030000u, 0x6B5F4E39u, 0x616C7171u,
        0x2B233C51u, 0x69696851u, 0x29133258u, 0x716B5D46u, 0x6960646Fu, 0x604B6369u, 0x5F636969u, 0x5D6C716Du,
        0x6F442F48u, 0x6177A39Bu, 0x5D6C716Du, 0x3D212D48u, 0x71706857u, 0x69695D68u, 0x49344F67u, 0x7170695Du,
        0x3850616Cu, 0x63523B24u, 0x6870716Du, 0x0E2C465Au, 0x00000000u, 0x00000000u, 0x4F290200u, 0x68696967u,
        0x00052D52u, 0x69674F28u, 0x17375B69u, 0x69695632u, 0x243C5F69u, 0x6B60503Bu, 0x5E6A7171u, 0x001D374Du,
        0x0E000000u, 0x69695B37u, 0x68696969u, 0x364A5963u, 0x2507031Eu, 0x6F655540u, 0x54646E71u, 0x5D3A243Du,
        0x4A666969u, 0x65533828u, 0x5D6A716Fu, 0x55696967u, 0x65543A31u, 0x5A636D6Eu, 0x50676969u, 0x68696958u,
        0x533A2D51u, 0x676E6E65u, 0x00012A50u, 0x32150000u, 0x3E3E3E3Eu, 0x3E3E3E3Eu, 0x16263B3Eu, 0x46423828u,
        0x22344046u, 0x3E3D2F16u, 0x1A233A3Eu, 0x3E3E3E34u, 0x32201C35u, 0x4446453Eu, 0x211A2D3Bu, 0x3E3E3E39u,
        0x00001532u, 0x3E321500u, 0x2C3D3E3Eu, 0x1900000Eu, 0x3E3E3E34u, 0x000A2A3Cu, 0x00000000u, 0x41372815u,
        0x39424646u, 0x1703182Bu, 0x3E3E3E33u, 0x0A001D37u, 0x46423623u, 0x3E3A3C45u, 0x3B2F3C3Eu, 0x393C3E3Eu,
        0x37434644u, 0x6F441D24u, 0x4E77A39Bu, 0x37434644u, 0x1C030D24u, 0x46463F31u, 0x3E3E383Fu, 0x2419323Eu,
        0x46464035u, 0x152A3942u, 0x3B2C1805u, 0x3F454643u, 0x000B2133u, 0x00000000u, 0x00000000u, 0x32150000u,
        0x3E3E3E3Eu, 0x00001733u, 0x3E3E3215u, 0x0521393Eu, 0x3E3E351Bu, 0x09243A3Eu, 0x42382917u, 0x36414646u,
        0x00001327u, 0x00000000u, 0x3E3E3921u, 0x3E3E3E3Eu, 0x11233039u, 0x04000000u, 0x453D2F1Cu, 0x2E3C4446u,
        0x3A230A1Au, 0x2F3D3E3Eu, 0x3D2E1812u, 0x38414645u, 0x353E3E3Eu, 0x3C2E191Bu, 0x373B4343u, 0x323E3E3Eu,
        0x3E3E3E37u, 0x2E191733u, 0x3E43433Du, 0x00001531u, 0x0C000000u, 0x14141414u, 0x14141414u, 0x00041214u,
        0x1C190F01u, 0x000B161Bu, 0x14130A00u, 0x00011114u, 0x1414140Du, 0x0A00000Eu, 0x1A1C1B15u, 0x00000512u,
        0x14141410u, 0x0000000Cu, 0x140C0000u, 0x07131414u, 0x00000000u, 0x1414140Du, 0x00000613u, 0x00000000u,
        0x170E0100u, 0x10181C1Cu, 0x00000003u, 0x1414140Du, 0x0000000Fu, 0x1C180E00u, 0x1411131Bu, 0x120A1314u,
        0x11131414u, 0x0F191C1Au, 0x6F441901u, 0x4C77A39Bu, 0x0F191C26u, 0x00000000u, 0x1C1B160Au, 0x14141016u,
        0x00000C14u, 0x1C1B160Du, 0x00031019u, 0x12050000u, 0x161B1C19u, 0x0000000Bu, 0x00000000u, 0x00000000u,
        0x0C000000u, 0x14141414u, 0x0000000Du, 0x14140C00u, 0x00001014u, 0x14140E00u, 0x00031114u, 0x180F0200u,
        0x0E171C1Cu, 0x00000000u, 0x00000000u, 0x14141000u, 0x14141414u, 0x0000070Fu, 0x00000000u, 0x1A130700u,
        0x06131A1Cu, 0x11010000u, 0x0A131414u, 0x14070000u, 0x10181C1Bu, 0x0E141414u, 0x13070000u, 0x0F121919u,
        0x0C141414u, 0x1414140Fu, 0x0700000Du, 0x14191913u, 0x0000000Au, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x6E441900u, 0x4C77928Fu, 0x00000021u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x5E3D1500u, 0x45626666u, 0x0000001Du, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x39240400u, 0x293A3C3Cu, 0x0000000Bu,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x0F020000u, 0x05101111u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u,
        0x00000000u
    };
    float SideLetter(int x, int y)
    {
        uint k = (uint)clamp(y, 0, 24) * 292u + (uint)clamp(x, 0, 291);
        return (float)((SIDE_FONT[k >> 2] >> ((k & 3u) * 8u)) & 255u);
    }
    float3 SideMarks(float3 col, float2 uv, float upPic)
    {
        float3 r = col;
        float white = exp2(-_CamExposure);                                   // VRChat's Exposure comes after this
        float t = SidePos(uv) + 0.5;
        [branch]
        if (_SideLabels > 0.5)
        {
            float2 px = floor(uv * _ScreenParams.xy) + 0.5;
            px.y = upPic > 0.0 ? px.y : _ScreenParams.y - px.y;              // y up
            float tall = gSideTall ? _ScreenParams.x : _ScreenParams.y;      // the photo's height
            float h = gSideTall ? px.x : px.y;
            if (gSideUp.x + gSideUp.y < 0.0) h = tall - h;                   // from the photo's bottom
            float cell = min(0.03 * tall, 0.034 * gSideMid) / 14.0;          // a capital is 14 cells
            bool after = t < gSideMid;
            float2 plate = float2(after ? 180.0 : 128.0, 28.0);
            float2 q = float2(after ? t / cell - 16.0 : plate.x - ((gSideN - t) / cell - 16.0), h / cell - 16.0);
            if (all(q >= 0.0) && all(q < plate))
            {
                r = lerp(r, 0.0, 0.7);
                // in the letters' cells: x from the left, y down (their baseline is 18 cells down, 7 above the plate's edge)
                float2 g = float2(q.x - 4.0 + (after ? 0.0 : 172.0), 25.0 - q.y) - 0.5;
                float2 b = floor(g), f = g - b;
                int2 a = (int2)b;
                bool has = b.y >= 0.0 && b.y < 24.0 && b.x >= (after ? 0.0 : 172.0) && b.x < (after ? 171.0 : 291.0);
                if (has)
                {
                    float d = lerp(lerp(SideLetter(a.x, a.y), SideLetter(a.x + 1, a.y), f.x),
                                   lerp(SideLetter(a.x, a.y + 1), SideLetter(a.x + 1, a.y + 1), f.x), f.y);
                    r = lerp(r, white, saturate((d - 127.5) * (3.0 / 127.5) * cell + 0.5));
                }
            }
        }
        if (_SideLine > 0.5 && abs(t - gSideMid) < max(round(gSideN / 1920.0), 1.0)) r = white;
        return r;
    }

    Texture2DArray _Backdrops;          // 1920 x 1080 sRGB pictures, no mips; the foregrounds after the backdrops
    SamplerState sampler_Backdrops;
    float _PopDepthOn, _PopDistance01, _PopFollow, _PopBehind01, _BarTilt, _BarWobble, _BarWobbleSpeed01;
    float _Distortion, _DistortionCubic, _AutoFit, _Zoom;
    float _ShiftV, _ShiftH, _TiltShift;
    // Shift in degrees, 0 while Tilt-Shift is off
    float ShiftVDeg() { return _TiltShift > 0.5 ? clamp(_ShiftV, -45.0, 45.0) : 0.0; }
    float ShiftHDeg() { return _TiltShift > 0.5 ? clamp(_ShiftH, -45.0, 45.0) : 0.0; }
    float _CA;
    float _BloomOn, _BloomIntensity, _BloomThreshold, _BloomKnee, _BloomRadius;
    float4 _BloomTint;
    float _VigAmount, _VigMidpoint, _VigRoundness, _VigFeather, _VigHighlights, _VigStyle;
    float4 _VigColor;
    float _FalseColor, _ZebraHigh, _ZebraLow, _ZebraHighLevel, _ZebraLowLevel, _ZebraWidth, _ZebraSpeed;
    float _WBTemp01, _WBTint, _WBExtraR, _WBExtraB, _Saturation, _Vibrance, _Contrast, _Dehaze, _DehazeTint;
    float _ToneHighlights, _ToneShadows, _ToneWhites, _ToneBlacks;
    float _AOOn, _AOStrength, _AORadius01, _AOView, _AOHighlights, _AOQualityLevel01, _AOQualityExt, _AOFadeStart, _AOFadeEnd;
    float _AOMethod, _AOThickness01, _AOBounce, _AOSmooth;

    // AO Quality: a work multiplier, 1x .. 8x, or up to 64x with Extended Quality on. Each
    // method's sample counts grow as base * Q^e, with the exponents of a method summing to 1
    // (e.g. RMAO rays ^0.65 and steps ^0.35), so Qx costs about Q times 1x. 2x and up also
    // smooth the stored AO over 8x8 pixels instead of 4x4.
    // Above 8x, the total work is kept at or under 64x at 4K: an 8K photo gets up to 16x, so
    // one huge frame can't stall the GPU long enough for Windows to reset the driver.
    float AOQ()
    {
        float q = exp2(6.0 * saturate(_AOQualityLevel01));
        float cap = 8.0;
        if (_AOQualityExt > 0.5)
            cap = max(8.0, min(64.0, 64.0 * (3840.0 * 2160.0) / (_ScreenParams.x * _ScreenParams.y)));
        return clamp(q, 1.0, cap);
    }
    int AOCount(float base, float e) { return max(1, (int)round(base * pow(AOQ(), e))); }
    bool AOWideSmoothing() { return AOQ() >= 1.5; }
    float _FlareOn, _FlareIntensity01, _FlareThreshold01, _FlareLength01, _FlareHue, _FlareSat;
    float _FlareNeutral, _FlareAngle01, _FlareShape, _FlareFalloff01, _FlareThickness01;

    // 0 = GTAO, 1 = GTAO Hybrid, 2 = RMAO (ray-marched), 3 = Cone RMAO, 4 = MSVO,
    // 5 = Scalable AO, 6 = classic SSAO
    int AOMethod() { return (int)round(clamp(_AOMethod, 0.0, 6.0)); }
    bool AOUsesThickness() { int m = AOMethod(); return m >= 1 && m <= 3; }  // GTAO Hybrid, RMAO, Cone RMAO

    struct appdata
    {
        float4 vertex : POSITION;
        float2 uv : TEXCOORD0;
        UNITY_VERTEX_INPUT_INSTANCE_ID
    };

    struct v2f
    {
        float4 pos : SV_POSITION;
        float4 grabPos : TEXCOORD0;
        float4 screenPos : TEXCOORD1;
        UNITY_VERTEX_OUTPUT_STEREO
    };

    // vertAny: drawn whatever the grabs hold; vert: only while the unnamed ones are this frame's
    v2f vertAny (appdata v)
    {
        v2f o;
        UNITY_SETUP_INSTANCE_ID(v);
        UNITY_INITIALIZE_OUTPUT(v2f, o);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);

        bool show = _Enabled > 0.5 && _VRChatMirrorMode < 0.5 && _VRChatCameraMode > 0.5;
        // Hidden: a degenerate triangle, so nothing is drawn at ~zero cost (o.pos stays 0).
        // One return only: an early one makes the compiler warn where DofVert calls this.
        if (show)
        {
            // Ignore where the quad actually is: stretch it over the whole screen.
            // Requires a mesh whose UVs span 0..1 (Unity's built-in Quad works).
            o.pos = float4(v.uv * 2.0 - 1.0, 0.5, 1.0);
            o.grabPos = ComputeGrabScreenPos(o.pos);
            o.screenPos = ComputeScreenPos(o.pos);
        }
        return o;
    }

    v2f vert (appdata v)
    {
        v2f o = vertAny(v);
        if (!MarkIn(0)) o.pos = float4(0, 0, 0, 0);
        return o;
    }

    // AE carry pass only: also drawn in mirror views (VRChat renders a mirror in the camera's
    // shot right before the camera itself, and the mirror's draw of this object takes the
    // once-a-frame named grab first). There it only relays last frame's meter bytes, so the
    // mirror's grab still holds them (see fragAECarry).
    v2f vertCarry (appdata v)
    {
        v2f o;
        UNITY_SETUP_INSTANCE_ID(v);
        UNITY_INITIALIZE_OUTPUT(v2f, o);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
        bool show = _Enabled > 0.5 && _AEOn > 0.5 && (_VRChatMirrorMode > 0.5 || _VRChatCameraMode > 0.5);
        if (show)
        {
            o.pos = float4(v.uv * 2.0 - 1.0, 0.5, 1.0);
            o.grabPos = ComputeGrabScreenPos(o.pos);
            o.screenPos = ComputeScreenPos(o.pos);
        }
        return o;
    }

    bool FrontPicked();
    // Visible frame: returns whether bars are on, and the frame's half-extents in UV space
    bool GetFrame(float aspect, out float2 halfExt)
    {
        bool letterbox = _Letterbox > 0.5;
        float target = _Aspect;
        if (_UsePresets > 0.5)
        {
            // The 0% threshold sits at half the zone so a preset landing exactly on OFF_ZONE
            // can't flicker to the default
            float s = saturate(_AspectSelect);
            if (s < OFF_ZONE * 0.5)
            {
                target = _ZeroAspect; // 0% = default ratio (16:9)
            }
            else
            {
                float t = saturate((s - OFF_ZONE) / (1.0 - OFF_ZONE));
                target = exp(log(max(_MaxAspect, 1.0)) * (1.0 - t)); // widest -> 1:1
            }
        }
        if (FrontPicked()) target = _ZeroAspect;    // a backdrop with a foreground: always 16:9

        halfExt = 0.5;
        if (letterbox)
        {
            target = max(target, 0.01);
            if (target > aspect) halfExt.y = 0.5 * aspect / target;   // wider: bars top/bottom
            else                 halfExt.x = 0.5 * target / aspect;   // taller: bars left/right
        }
        return letterbox;
    }

    // Position in the (tilted) frame, in pixels from the image center. The frame is rotated by
    // the current tilt around the center, so un-rotating the pixel puts it in the frame's own axes.
    // Tilt Wobble: the tilt swings smoothly between -Bar Tilt and +Bar Tilt on its own (a sine
    // on the shader clock), so rapid photos each get a different angle, up to Bar Tilt.
    float WobbleHz() { return 0.05 * exp2(6.0 * saturate(_BarWobbleSpeed01)); }   // 0.05..3.2
    float BarTiltNow()
    {
        if (_BarWobble < 0.5) return _BarTilt;
        return _BarTilt * sin(6.2831853 * WobbleHz() * _Time.y);
    }

    float2 FramePixels(float2 uv)
    {
        float2 pix = (uv - 0.5) * _ScreenParams.xy;
        float a = radians(BarTiltNow());
        float s = sin(a), c = cos(a);
        return float2(c * pix.x + s * pix.y, -s * pix.x + c * pix.y);
    }

    // Bar coverage (0..1, 1-pixel anti-aliased edge) times bar opacity
    float BarAlpha(float2 uv)
    {
        float aspect = _ScreenParams.x / _ScreenParams.y;
        float2 halfExt;
        if (!GetFrame(aspect, halfExt)) return 0.0;
        // Letterbox = two strips above/below, pillarbox = two strips left/right. Tilting turns
        // them into slanted strips that run past the image edges (no cut-off corners).
        float2 halfPix = halfExt * _ScreenParams.xy;            // frame half-size in pixels
        float2 m = saturate(abs(FramePixels(uv)) - halfPix + 0.5); // 0 inside frame, 1 in bar
        float bar;
        if (halfExt.y < 0.4999)      bar = m.y;   // wider than the image: top/bottom strips
        else if (halfExt.x < 0.4999) bar = m.x;   // narrower: left/right strips
        else                         bar = 0.0;   // same shape as the image (16:9): no bars
        bool isCapture = _VRChatCameraMode > 2.5;
        float opacity = isCapture ? _BarColor.a : _PreviewBarOpacity * _BarColor.a;
        return bar * opacity;
    }

    // A depth texture made for THIS camera (same width as what's being rendered). Guards against
    // worlds with no depth texture, and against reusing another camera's depth.
    bool DepthUsable()
    {
        return _CameraDepthTexture_TexelSize.z > 16.0 &&
               abs(_CameraDepthTexture_TexelSize.z - _ScreenParams.x) < 1.5;
    }

    bool PopActive()
    {
        return _PopDepthOn > 0.5 && DepthUsable();
    }

    // Follow Autofocus: the background starts Distance Behind Subject behind the focus distance.
    // gMaskFocus = that distance (m); the passes that use the split (backdrop cut-out, Lens, DoF, Finish,
    // Bars) set it first.
    static float gMaskFocus = 1.5;
    bool BackdropWanted() { return _BackdropOn > 0.5 && _BackdropCount > 0.5; }      // (it uses the split as well)
    bool PopFollowOn() { return _PopFollow > 0.5 && (_PopDepthOn > 0.5 || BackdropWanted()) && DepthUsable(); }
    float PopBehindMeters() { return 0.05 * exp2(saturate(_PopBehind01) * log2(100.0)); }          // 0.05 m .. 5 m, log scale
    float PopDistanceMeters()
    {
        float byHand = 0.25 * exp2(saturate(_PopDistance01) * log2(40.0)); // 0.25 m .. 10 m, log scale
        return _PopFollow > 0.5 ? gMaskFocus + PopBehindMeters() : byHand;
    }
    // Half the width of the blend at the split: 3% of the distance, but never so wide that it
    // reaches a far subject when the split follows it
    float PopBlendMeters(float dist)
    {
        return _PopFollow > 0.5 ? min(dist * 0.03, 0.25 * PopBehindMeters()) : dist * 0.03;
    }

    // ---- Background Mask: _PopDepthOn turns on the depth split at the Background Distance
    // (_PopDistance01). Pop-Out Over Bars (GTA), Background Exposure and Highlight Recovery all use it.
    // Background Exposure: brightens or darkens everything farther than the Background
    // Distance, leaving the subject alone. Uses the same depth split as the bars, with a slight blend (+-3% of the distance) so the boundary
    // isn't a hard step along a sloping floor.
    bool BgExposureActive()
    {
        return PopActive() && abs(_BgExposure) > 0.001;
    }

    float BgAmount(float eye, float dist)
    {
        float soft = PopBlendMeters(dist);
        return saturate((eye - dist + soft) / (2.0 * soft));
    }

    // g = grab UV. One depth read: for bloom taps.
    float BgGain1(float2 g, float depthFlip)
    {
        float2 d = 0.5 + (g - 0.5) * float2(1.0, depthFlip);
        float eye = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(saturate(d), 0, 0)));
        return exp2(_BgExposure * BgAmount(eye, PopDistanceMeters()));
    }

    // ---- Backdrop: a picture instead of everything beyond the Background Distance (the same split,
    // whether or not the Background Mask is on). The cut-out pass blacks the hidden world out, so it
    // can't glow, flare or be metered; the Lens pass puts the picture there, over the whole output
    // frame (not bent by the lens effects); Finish leaves it out of LensFX's Color.
    float _SSRView;
    bool BackdropActive()
    {
        bool reflView = _SSRView > 0.5 && _SSROn > 0.5 && _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;
        return BackdropWanted() && FxOn() && DepthUsable() && !reflView && !SideBlocks();
    }
    // Farther than this, nothing of the world is left (gMaskFocus set first)
    float BackdropHidesFrom()
    {
        float dist = PopDistanceMeters();
        return dist + PopBlendMeters(dist);
    }
    float BackdropPicked() { return clamp(round(_BackdropIndex), 0.0, max(_BackdropCount - 1.0, 0.0)); }
    // One packed picture at output position uv. It fills the frame (cropped if the shapes differ).
    // upPic = +1 if uv.y goes up the picture. With the camera turned on its side or upside down it
    // turns along in quarter turns, so it's upright in the photo; a smaller tilt leaves it
    // straight in the frame.
    float4 BackdropPicture(float2 uv, float upPic, float slice)
    {
        float aspect = _ScreenParams.x / _ScreenParams.y;
        float2 up = float2(UNITY_MATRIX_V._m01, UNITY_MATRIX_V._m11);      // the world's up in the picture
        float2 u = float2(0.0, 1.0);
        if (abs(up.x) > abs(up.y) && abs(up.x) > 0.35) u = float2(up.x > 0.0 ? 1.0 : -1.0, 0.0);
        else if (up.y < -0.35) u = float2(0.0, -1.0);
        float2 across = float2(u.y, -u.x);
        float2 p = float2((uv.x - 0.5) * aspect, (uv.y - 0.5) * upPic);
        float2 size = float2(abs(across.x) * aspect + abs(across.y), abs(u.x) * aspect + abs(u.y));
        float h = max(size.x * 9.0 / 16.0, size.y);                        // the picture's height, in frame heights
        float2 t = 0.5 + float2(dot(p, across) * 9.0 / 16.0, dot(p, u)) / h;
        // Smaller than the picture (a 720p preview): four looks per pixel, so nothing shimmers
        float2 d = 0.25 / (h * _ScreenParams.y) * float2(9.0 / 16.0, 1.0);
        float2 e = d.y * 4.0 > 1.02 / 1080.0 ? d : float2(0.0, 0.0);
        return 0.25 * (_Backdrops.SampleLevel(sampler_Backdrops, float3(t + e, slice), 0)
                     + _Backdrops.SampleLevel(sampler_Backdrops, float3(t - e, slice), 0)
                     + _Backdrops.SampleLevel(sampler_Backdrops, float3(t + float2(e.x, -e.y), slice), 0)
                     + _Backdrops.SampleLevel(sampler_Backdrops, float3(t - float2(e.x, -e.y), slice), 0));
    }
    // As light the camera's Exposure turns back into the picture's own brightness
    float3 BackdropColor(float2 uv, float upPic)
    {
        return BackdropPicture(uv, upPic, BackdropPicked()).rgb * exp2(-_CamExposure);
    }

    // ---- Foreground: "name_FG.png" goes with the backdrop "name.png" and hides the subject wherever
    // it isn't see-through. Install sets one bit per backdrop that has one; their slices follow the
    // backdrops', in the same order. Drawn in Finish (see FrontOver). Such a backdrop never lets
    // the subject pop out over the bars: it would jump in front of its own foreground there. And
    // it always gets the 16:9 frame (see GetFrame).
    bool FrontPicked()
    {
        uint k = (uint)BackdropPicked();
        uint bits = (uint)round(k < 16u ? _BackdropFrontA : _BackdropFrontB);
        return BackdropWanted() && ((bits >> (k & 15u)) & 1u) != 0u;
    }
    float FrontSlice()
    {
        uint k = (uint)BackdropPicked();
        uint bits = (uint)round(_BackdropFrontA) | ((uint)round(_BackdropFrontB) << 16u);
        return _BackdropCount + (float)countbits(bits & ((1u << k) - 1u));      // those of the backdrops before it come first
    }

    // Highlight Recovery (Keep Highlights, Light Spacing, Light Boost): on with the Background
    // Mask and its own switch, Keep Highlights above 0, whatever Background Exposure is
    bool CityLightsActive()
    {
        return PopActive() && _BgHiRec > 0.5 && _BgKeepHi > 0.001;
    }

    // How much this pixel is background (0..1). Five depth reads (this pixel and its four
    // neighbours) so the subject's outline is anti-aliased instead of a jagged staircase.
    float BgMask(float2 g, float depthFlip)
    {
        float2 px = 1.0 / _ScreenParams.xy;
        float dist = PopDistanceMeters();
        float m = 0.0;
        const float2 offs[5] = { float2(0, 0), float2(1, 0), float2(-1, 0), float2(0, 1), float2(0, -1) };
        [unroll]
        for (int t = 0; t < 5; t++)
        {
            float2 d = 0.5 + (g + offs[t] * px - 0.5) * float2(1.0, depthFlip);
            float eye = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(saturate(d), 0, 0)));
            m += BgAmount(eye, dist) * (t == 0 ? 0.4 : 0.15);
        }
        return m;
    }

    // How much of an output pixel shows the backdrop; g = where its colour comes from in the
    // source picture. Past the source picture's edges (lens effects with Auto Fit off): all of it.
    float BackdropCover(float2 g, float depthFlip)
    {
        return all(g == saturate(g)) ? BgMask(g, depthFlip) : 1.0;
    }

    // ---- Lens distortion strength.
    // Pincushion (negative): k = 1 + 0.5 * dial * r^2, as before (-1 = -0.5).
    // Barrel (positive): a fisheye-style curve, k(rho) = tan(rho * theta) / (rho * theta), with
    // rho = distance from the centre (corner = 1). Up to moderate strength it looks like the
    // old r^2 barrel; at full strength it's a near-180-degree fisheye. The dial sets how much
    // the centre is magnified once the corners are fitted back to the frame: 16^dial, so
    // +1 = 16x. theta is found from that by bisection (tan(t)/t grows steadily on 0..pi/2).
    float BarrelThetaOf(float dist)
    {
        float M = exp2(4.0 * saturate(dist));             // centre magnification, 1 .. 16
        float lo = 0.0, hi = 1.5706;
        [loop]
        for (int i = 0; i < 24; i++)
        {
            float m = 0.5 * (lo + hi);
            if (tan(m) / m < M) lo = m; else hi = m;
        }
        return 0.5 * (lo + hi);
    }
    float BarrelTheta() { return BarrelThetaOf(_Distortion); }

    // k = how much farther out (as a factor) this pixel samples the source; r2 = rho^2
    // Shift (perspective correction, the other half of tilt-shift): the picture a level
    // camera with a shifted lens would take, made from the real, tilted camera's picture.
    // g = a point of that level picture (0..1 UV); returns where it is in the real picture.
    // Vertical Shift = how far the real camera is tilted up (degrees), Horizontal = turned
    // right. Auto Zoom to Hide Edges zooms in so no corner reaches past the real picture.
    bool ShiftActive() { return abs(ShiftVDeg()) > 0.01 || abs(ShiftHDeg()) > 0.01; }
    float2 ShiftMap(float2 g, float upSign, float kk)
    {
        float a = radians(ShiftVDeg());
        float b = radians(ShiftHDeg());
        float3 f = float3(sin(b) * cos(a), sin(a), cos(b) * cos(a));   // real camera's forward
        float3 r = float3(cos(b), 0.0, -sin(b));                        // its right
        float3 u = cross(f, r);                                         // its up
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float2 v = float2(g.x - 0.5, (g.y - 0.5) * upSign) * 2.0 / proj;
        float3 P = f / f.z + float3(v * kk, 0.0);
        float w = dot(P, f);
        if (w <= 1e-4) return float2(-1.0, -1.0);                       // behind: outside
        float2 x = float2(dot(P, r), dot(P, u)) / w;
        return 0.5 + float2(x.x, x.y * upSign) * proj * 0.5;
    }
    // Scale of the level picture: 1 / (f.z) keeps the middle the same size, then Auto Zoom
    // sizes it so the four corners land just inside the real picture (four refinements)
    float ShiftScale(float upSign)
    {
        float a = radians(ShiftVDeg());
        float b = radians(ShiftHDeg());
        float kk = 1.0 / (cos(a) * cos(b));
        if (_AutoFit < 0.5) return kk;
        [unroll]
        for (int it = 0; it < 4; it++)
        {
            float worst = 0.0;
            [unroll]
            for (int c = 0; c < 4; c++)
            {
                float2 corner = float2(c & 1, c >> 1);
                float2 q = ShiftMap(corner, upSign, kk);
                float2 e = abs(q - 0.5) / 0.5;
                worst = max(worst, q.x < -0.5 ? 4.0 : max(e.x, e.y));
            }
            kk /= max(worst, 1e-3);
        }
        return kk * 0.98;
    }
    // Level-picture UV -> real-picture UV (no change with Shift at 0)
    float2 ApplyShift(float2 g, float upSign, float kk)
    {
        return ShiftActive() ? ShiftMap(g, upSign, kk) : g;
    }

    float DistortKOf(float dist, float r2, float theta)
    {
        float x = max(sqrt(r2) * theta, 1e-4);
        return dist <= 0.0 ? 1.0 + 0.5 * dist * r2 : tan(min(x, 1.5704)) / x;
    }
    float DistortK(float r2, float theta) { return DistortKOf(_Distortion, r2, theta); }

    float AORadiusMeters()
    {
        return 0.05 * exp2(saturate(_AORadius01) * log2(25.0));   // 0.05 m .. 1.25 m, log scale
    }

    float AOThicknessMeters()
    {
        return 0.05 * exp2(saturate(_AOThickness01) * log2(25.0)); // 0.05 m .. 1.25 m, log scale
    }

    // White balance dial -> Kelvin. Linear in mired (perceptually even) on each half:
    // 0 = 2500 K, 0.5 = 6500 K (neutral, no change), 1 = 12000 K. Must match LensFXInstaller.cs
    // and the LensFX Controller app.
    float DialToKelvin(float t)
    {
        t = saturate(t);
        float m0 = 1e6 / 2500.0, m5 = 1e6 / 6500.0, m1 = 1e6 / 12000.0;
        float m = t < 0.5 ? lerp(m0, m5, t * 2.0) : lerp(m5, m1, t * 2.0 - 1.0);
        return 1e6 / m;
    }
    // ---- Screen-space ambient occlusion from the camera's depth texture ----
    // g = position in grab-texture UV. depthFlip maps grab UV to depth-texture UV (they can
    // be vertically flipped relative to each other); positions are rebuilt consistently in
    // grab space, so the occlusion math doesn't care which way up it is.
    float Bayer4(uint2 q)
    {
        const float m[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
        return m[q.y * 4u + q.x];
    }

    float SceneEyeDepth(float2 g, float depthFlip)
    {
        float2 d = 0.5 + (g - 0.5) * float2(1.0, depthFlip);
        float raw = SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(saturate(d), 0, 0));
        return LinearEyeDepth(raw);
    }

    float3 ViewPos(float2 g, float z, float2 proj)
    {
        return float3((g * 2.0 - 1.0) * z / proj, z);
    }

    float FastAcos(float x)
    {
        float ax = abs(x);
        float r = sqrt(1.0 - ax) * (1.5707963 + ax * (-0.2121144 + ax * (0.0742610 - 0.0187293 * ax)));
        return x >= 0.0 ? r : 3.14159265 - r;
    }

    float3 ViewPosAt(float2 g, float depthFlip, float2 proj)
    {
        return ViewPos(g, SceneEyeDepth(g, depthFlip), proj);
    }

    // Surface direction from depth. On each axis it looks two pixels each way and uses the side
    // whose straight-line extrapolation lands on this pixel's depth, so silhouette edges don't
    // borrow the background's slope (what made the old edges look harsh / oversharpened).
    float3 ReconstructNormal(float2 g, float3 P, float depthFlip, float2 proj)
    {
        float2 tx = 1.0 / _ScreenParams.xy;
        float2 ox = float2(tx.x, 0), oy = float2(0, tx.y);
        float3 r1 = ViewPosAt(g + ox, depthFlip, proj), r2 = ViewPosAt(g + 2.0 * ox, depthFlip, proj);
        float3 l1 = ViewPosAt(g - ox, depthFlip, proj), l2 = ViewPosAt(g - 2.0 * ox, depthFlip, proj);
        float3 u1 = ViewPosAt(g + oy, depthFlip, proj), u2 = ViewPosAt(g + 2.0 * oy, depthFlip, proj);
        float3 d1 = ViewPosAt(g - oy, depthFlip, proj), d2 = ViewPosAt(g - 2.0 * oy, depthFlip, proj);
        float3 dx = abs(2.0 * r1.z - r2.z - P.z) < abs(2.0 * l1.z - l2.z - P.z) ? r1 - P : P - l1;
        float3 dy = abs(2.0 * u1.z - u2.z - P.z) < abs(2.0 * d1.z - d2.z - P.z) ? u1 - P : P - d1;
        float3 n = normalize(cross(dy, dx));
        return dot(n, P) > 0.0 ? -n : n;                      // face the camera
    }

    // Smoothed surface direction for AO. ReconstructNormal sees a low-poly mesh as its flat
    // faces, so AO steps at every face edge (the depth image has no smooth vertex normals).
    // This measures the surface across about Normal Smoothing (a face or so) instead of 1-2
    // pixels: central differences at that width and at half of it, averaged. A sample only
    // counts if the surface bends less than ~24 degrees to reach it and the half-width sample
    // does too, so separate objects, creases and silhouettes aren't blended in (one side is
    // used if only one qualifies; the face direction if neither). sinDelta = how far it tilts
    // from the face, used to keep a face from shading itself.
    bool SmoothSampleOK(float3 S, float3 P, float3 Nf, float maxLen)
    {
        float3 d = S - P;
        float L = length(d) + 1e-9;
        return abs(dot(d, Nf)) < 0.45 * L && L < maxLen;
    }
    float3 SecantNormal(float3 P, float3 r, float3 l, float3 u, float3 dn,
                        bool cr, bool cl, bool cu, bool cd, float3 Nf)
    {
        if (!(cr || cl) || !(cu || cd)) return Nf;
        float3 dx = (cr && cl) ? r - l : (cr ? r - P : P - l);
        float3 dy = (cu && cd) ? u - dn : (cu ? u - P : P - dn);
        float3 n = normalize(cross(dy, dx));
        return dot(n, P) > 0.0 ? -n : n;
    }
    float3 AONormal(float2 g, float3 P, float depthFlip, float2 proj, out float sinDelta)
    {
        float3 Nf = ReconstructNormal(g, P, depthFlip, proj);
        sinDelta = 0.0;
        float size = _AOSmooth * 0.01;                         // metres
        if (size < 0.0005) return Nf;
        float2 res = _ScreenParams.xy;
        float pix = P.z / (proj.y * res.y * 0.5);              // metres per pixel at this depth
        // At least 3 pixels: far away, a 1-2 pixel face direction is mostly depth noise, which
        // made small shapes shade each other at random
        float k = clamp(round(size / pix), 3.0, 48.0);
        float kh = max(floor(k * 0.5), 1.0);
        float maxLen = 3.0 * k * pix;
        float2 ox = float2(1.0 / res.x, 0.0), oy = float2(0.0, 1.0 / res.y);
        float3 hr = ViewPosAt(g + kh * ox, depthFlip, proj), hl = ViewPosAt(g - kh * ox, depthFlip, proj);
        float3 hu = ViewPosAt(g + kh * oy, depthFlip, proj), hd = ViewPosAt(g - kh * oy, depthFlip, proj);
        float3 fr = ViewPosAt(g + k * ox, depthFlip, proj), fl = ViewPosAt(g - k * ox, depthFlip, proj);
        float3 fu = ViewPosAt(g + k * oy, depthFlip, proj), fd = ViewPosAt(g - k * oy, depthFlip, proj);
        bool chr = SmoothSampleOK(hr, P, Nf, maxLen), chl = SmoothSampleOK(hl, P, Nf, maxLen);
        bool chu = SmoothSampleOK(hu, P, Nf, maxLen), chd = SmoothSampleOK(hd, P, Nf, maxLen);
        bool cfr = chr && SmoothSampleOK(fr, P, Nf, maxLen), cfl = chl && SmoothSampleOK(fl, P, Nf, maxLen);
        bool cfu = chu && SmoothSampleOK(fu, P, Nf, maxLen), cfd = chd && SmoothSampleOK(fd, P, Nf, maxLen);
        float3 n = SecantNormal(P, fr, fl, fu, fd, cfr, cfl, cfu, cfd, Nf)
                 + SecantNormal(P, hr, hl, hu, hd, chr, chl, chu, chd, Nf);
        n = normalize(n);
        sinDelta = length(cross(Nf, n));
        return n;
    }

    // Highest horizon (as a cosine from the view direction) along one side of a GTAO slice
    float HorizonCos(float2 g, float2 dirUV, float minT, float noiseB, int steps, float3 P, float3 V,
                     float3 axis, float R, float depthFlip, float2 proj)
    {
        float2 res = _ScreenParams.xy;
        float mx = -1.0;
        [loop]
        for (int j = 0; j < steps; j++)
        {
            float t = (j + noiseB) / steps;
            t = max(t * t * 0.85 + 0.15 * t, minT * (j + 1));   // denser near the pixel, >= 1 px apart
            float2 sg = (floor((g + dirUV * t) * res) + 0.5) / res; // the pixel centre that depth belongs to
            float3 dl = ViewPosAt(sg, depthFlip, proj) - P;
            dl -= axis * dot(dl, axis);                         // onto the slice plane
            float L = length(dl) + 1e-6;
            float ch = dot(dl, V) / L - 0.03;                  // small bias: flat surfaces stay clean
            float w = saturate(1.0 - L * L / (R * R));          // far samples don't count
            mx = max(mx, lerp(-1.0, ch, w));
        }
        return mx;
    }

    // GTAO ("ground-truth" ambient occlusion, Jimenez et al. 2016): for a few slice directions
    // around the pixel it finds the highest horizon on each side and integrates how much of the
    // cosine-weighted hemisphere above the surface is still open. Returns visibility
    // (1 = open, 0 = fully occluded).
    // fine = true:  16 slice rotations / step offsets in a 4x4 pixel pattern (AO pass; the
    //               effects pass smooths it -> full-resolution result)
    // fine = false: 4 patterns in a 2x2 block, averaged per block (fallback)
    float GTAOVisibility(float2 g, float depthFlip, float2 pixel, bool fine)
    {
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float z = SceneEyeDepth(g, depthFlip);
        if (z > _ProjectionParams.z * 0.98) return 1.0;      // sky / far plane
        float fade = saturate((z - _AOFadeStart) / max(_AOFadeEnd - _AOFadeStart, 1e-3));
        if (fade >= 1.0) return 1.0;                           // far scenery: no AO

        float3 P = ViewPos(g, z, proj);
        float sinDelta;
        float3 N = AONormal(g, P, depthFlip, proj, sinDelta);
        float3 V = normalize(-P);
        float R = AORadiusMeters();
        float2 radUV = min(0.5 * R / z * proj, 0.15);

        float noiseA, noiseB;
        if (fine)
        {
            float b = Bayer4((uint2)pixel & 3u);              // 0..15
            noiseA = b / 16.0;
            noiseB = frac(b * 0.618034);
        }
        else
        {
            uint idx = ((uint)pixel.x & 1u) * 2u + ((uint)pixel.y & 1u);
            noiseA = idx * 0.25;
            noiseB = frac(idx * 0.618034 + 0.25);
        }
        int slices = AOCount(2.0, 0.6);
        int steps = AOCount(4.0, 0.4);

        float vis = 0.0;
        [loop]
        for (int s = 0; s < slices; s++)
        {
            float phi = (s + noiseA) * (3.14159265 / slices);
            float2 d = float2(cos(phi), sin(phi));
            float3 dirV = float3(d, 0.0);
            float3 ortho = dirV - dot(dirV, V) * V;
            float3 axis = normalize(cross(dirV, V));
            float3 projN = N - axis * dot(N, axis);
            float pl = length(projN) + 1e-6;
            float n = (dot(ortho, projN) >= 0.0 ? 1.0 : -1.0) * FastAcos(saturate(dot(projN, V) / pl));

            float2 dirUV = d * radUV;
            float minT = 1.0 / max(length(dirUV * _ScreenParams.xy), 1e-3);
            float h0 = -FastAcos(HorizonCos(g, -dirUV, minT, noiseB, steps, P, V, axis, R, depthFlip, proj));
            float h1 =  FastAcos(HorizonCos(g,  dirUV, minT, noiseB, steps, P, V, axis, R, depthFlip, proj));
            h0 = n + max(h0 - n, -1.5707963);
            h1 = n + min(h1 - n,  1.5707963);
            float sn = sin(n), cn = cos(n);
            vis += pl * 0.25 * ((-cos(2.0 * h0 - n) + cn + 2.0 * h0 * sn) +
                                (-cos(2.0 * h1 - n) + cn + 2.0 * h1 * sn));
        }
        // An open surface integrates to ~0.95-0.98 with this few slices: rescale so it reads 1
        vis = saturate(vis / slices / 0.95);
        return lerp(vis, 1.0, fade);
    }

    // RMAO: ray-marched AO (screen-space ray tracing). Each pixel fires a few rays over its surface
    // in a cosine-weighted pattern and steps each one through the depth image. A ray is
    // blocked when it passes behind a visible surface by less than Thickness (so it can slip
    // behind thin things such as railings, arms or chair legs, which GTAO treats as solid),
    // and only by surfaces that really rise above this one and are within the AO Radius.
    // Closer hits count more. Returns visibility (1 = open).
    float RayMarchVisibility(float2 g, float depthFlip, float2 pixel, bool fine)
    {
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float z = SceneEyeDepth(g, depthFlip);
        if (z > _ProjectionParams.z * 0.98) return 1.0;      // sky / far plane
        float fade = saturate((z - _AOFadeStart) / max(_AOFadeEnd - _AOFadeStart, 1e-3));
        if (fade >= 1.0) return 1.0;

        float3 P = ViewPos(g, z, proj);
        float sinDelta;
        float3 N = AONormal(g, P, depthFlip, proj, sinDelta);
        float R = AORadiusMeters();
        float thick = AOThicknessMeters();

        float noiseA, noiseB;
        if (fine)
        {
            float b = Bayer4((uint2)pixel & 3u);
            noiseA = b / 16.0;
            noiseB = frac(b * 0.618034);
        }
        else
        {
            uint idx = ((uint)pixel.x & 1u) * 2u + ((uint)pixel.y & 1u);
            noiseA = idx * 0.25;
            noiseB = frac(idx * 0.618034 + 0.25);
        }
        int rays = AOCount(4.0, 0.65);
        int steps = AOCount(6.0, 0.35);

        float3 up = abs(N.y) < 0.9 ? float3(0, 1, 0) : float3(1, 0, 0);
        float3 T = normalize(cross(up, N));
        float3 B = cross(N, T);
        float2 res = _ScreenParams.xy;
        float pixM = z / (proj.y * res.y * 0.5);                // metres per pixel at this depth
        float minT = 1.5 * pixM;                                // about 1.5 pixels out at this depth
        // Start each ray just off the surface. Capped in metres: a lift that grows with distance
        // (it was 1% of the depth) lifted far-away rays clean over small shapes like hair tufts,
        // so their AO faded and broke up into blotches with distance.
        float lift = min(0.01 * z, 0.02 * R);

        float occ = 0.0;
        [loop]
        for (int r = 0; r < rays; r++)
        {
            float phi = 6.2831853 * (r + noiseA) / rays;
            float xi = frac(noiseB + r * 0.618034) * 0.98 + 0.01;
            float st = sqrt(xi), ct = sqrt(1.0 - xi);            // cosine-weighted direction
            float3 d = T * (cos(phi) * st) + B * (sin(phi) * st) + N * ct;
            float hitW = 0.0;
            [loop]
            for (int j = 0; j < steps; j++)
            {
                float t = (j + 0.5 + (noiseB - 0.5) * 0.9) / steps;
                t = max(t * t * R, minT);                       // denser near the pixel
                float3 Q = P + d * t + N * lift;                // lifted slightly off the surface
                if (Q.z < 0.05) break;
                float2 sg = 0.5 + 0.5 * Q.xy * proj / Q.z;      // back onto the screen
                if (any(sg < 0.0) || any(sg > 1.0)) break;      // left the frame: counts as open
                sg = (floor(sg * res) + 0.5) / res;             // the pixel centre that depth belongs to
                float3 S = ViewPosAt(sg, depthFlip, proj);
                float behind = Q.z - S.z;
                float3 dS = S - P;
                float dS2 = dot(dS, dS);
                if (behind > 0.002 * Q.z && behind < thick &&
                    dot(dS, N) > (0.05 + 1.2 * sinDelta) * sqrt(dS2) + pixM && dS2 < R * R)
                {
                    hitW = saturate(1.0 - (t / R) * (t / R));
                    break;
                }
            }
            occ += hitW;
        }
        float vis = 1.0 - occ / rays;
        return lerp(vis, 1.0, fade);
    }

    void AONoise(float2 pixel, bool fine, out float noiseA, out float noiseB)
    {
        if (fine)
        {
            float b = Bayer4((uint2)pixel & 3u);
            noiseA = b / 16.0;
            noiseB = frac(b * 0.618034);
        }
        else
        {
            uint idx = ((uint)pixel.x & 1u) * 2u + ((uint)pixel.y & 1u);
            noiseA = idx * 0.25;
            noiseB = frac(idx * 0.618034 + 0.25);
        }
    }

    // MSVO-style AO: multi-scale volumetric obscurance (Loos & Sloan 2010 line samples, combined
    // over several sphere sizes like MiniEngine / Unity's MSVO). For each size, how much of a
    // sphere around the point is buried behind the visible surfaces: half buried = open (a flat
    // surface cuts the sphere in half), more = occluded. No surface direction needed. The
    // original works on several downsampled depth images; avatars can't make those, so this
    // runs all sizes in one pass. Pairs of samples mirror each other exactly so slopes cancel.
    float MSVOVisibility(float2 g, float depthFlip, float2 pixel, bool fine)
    {
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float z = SceneEyeDepth(g, depthFlip);
        if (z > _ProjectionParams.z * 0.98) return 1.0;
        float fade = saturate((z - _AOFadeStart) / max(_AOFadeEnd - _AOFadeStart, 1e-3));
        if (fade >= 1.0) return 1.0;
        float3 P = ViewPos(g, z, proj);
        float R = AORadiusMeters();
        float noiseA, noiseB;
        AONoise(pixel, fine, noiseA, noiseB);
        bool hq = AOWideSmoothing();
        int scales = hq ? 4 : 3;
        int pairs = AOCount(4.0, 0.85);
        float2 res = _ScreenParams.xy;
        float rot = noiseA * 6.2831853;

        float visMin = 1.0, visSum = 0.0;
        [loop]
        for (int sc = 0; sc < scales; sc++)
        {
            float Rs = R * exp2((float)(sc - scales + 1));      // ..., R/4, R/2, R
            float2 radUV = min(0.5 * Rs / z * proj, 0.15);
            float occ = 0.0, wsum = 0.0;
            [loop]
            for (int k = 0; k < pairs; k++)
            {
                float r = sqrt((k + 0.5) / pairs) * 0.9;        // stay inside the sphere
                float a = k * 2.39996323 + rot;
                float2 offPix = round(float2(cos(a), sin(a)) * r * radUV * res);   // whole pixels
                [unroll]
                for (int side = 0; side < 2; side++)
                {
                    float2 sg = g + (side == 0 ? offPix : -offPix) / res;   // mirrored about this pixel
                    float zs = SceneEyeDepth(sg, depthFlip);
                    // The camera ray through that pixel, cut by the sphere: eye depths z0..z1
                    float3 d = normalize(ViewPos(sg, 1.0, proj));
                    float bq = dot(d, P);
                    float disc = bq * bq - dot(P, P) + Rs * Rs;
                    if (disc <= 0.0) continue;
                    float sq = sqrt(disc);
                    float z0 = (bq - sq) * d.z, z1 = (bq + sq) * d.z;
                    float L = max(z1 - z0, 1e-6);
                    if (z0 - zs > Rs) continue;                  // far in front: don't let it shade
                    occ += saturate((z1 - zs) / L) * L;          // buried part of the chord
                    wsum += L;
                }
            }
            float ob = wsum > 0.0 ? occ / wsum : 0.5;
            float v = saturate(2.03 - 2.0 * ob);                 // half buried = open
            visMin = min(visMin, v);
            visSum += v;
        }
        float vis = 0.5 * (visMin + visSum / scales);            // strongest size, softened by the rest
        return lerp(vis, 1.0, fade);
    }

    // Scalable Ambient Obscurance (McGuire, Mara & Luebke 2012): a spiral of samples around the
    // point; each one that rises above the surface adds obscurance, weighted by how directly
    // above it is and fading smoothly to zero at the AO Radius. The original reads a mip chain
    // of depth for wide radii; here it's a single pass.
    float SAOVisibility(float2 g, float depthFlip, float2 pixel, bool fine)
    {
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float z = SceneEyeDepth(g, depthFlip);
        if (z > _ProjectionParams.z * 0.98) return 1.0;
        float fade = saturate((z - _AOFadeStart) / max(_AOFadeEnd - _AOFadeStart, 1e-3));
        if (fade >= 1.0) return 1.0;
        float3 P = ViewPos(g, z, proj);
        float sinDelta;
        float3 N = AONormal(g, P, depthFlip, proj, sinDelta);
        float R = AORadiusMeters();
        float R2 = R * R;
        float2 radUV = min(0.5 * R / z * proj, 0.15);
        float noiseA, noiseB;
        AONoise(pixel, fine, noiseA, noiseB);
        int n = AOCount(11.0, 1.0);
        float2 res = _ScreenParams.xy;
        float bias = 0.002 * z + 0.01 * R;
        float eps = 0.16 * R2;
        float sum = 0.0;
        [loop]
        for (int i = 0; i < n; i++)
        {
            float alpha = (i + 0.5) / n;
            float ang = alpha * (7.0 * 6.2831853) + noiseA * 6.2831853;   // 7-turn spiral
            float2 sg = g + float2(cos(ang), sin(ang)) * alpha * radUV;
            sg = (floor(sg * res) + 0.5) / res;
            float3 v = ViewPosAt(sg, depthFlip, proj) - P;
            float vv = dot(v, v);
            float f = max(R2 - vv, 0.0);
            sum += f * f * f * max((dot(v, N) - bias - sinDelta * sqrt(vv)) / (eps + vv), 0.0);
        }
        float vis = max(0.0, 1.0 - 0.65 * sum / (R2 * R2 * R2) * (5.0 / n));
        return lerp(vis, 1.0, fade);
    }

    // Classic SSAO (Crytek, Crysis 2007): a small sphere of sample points around the point, in
    // screen space plus a depth offset. Each one hidden behind the depth image counts as occluded;
    // a flat surface hides about half, so half = open and more = darker. Depth only, no surface
    // direction. Kept old-school (8 points, 16 with High Quality, broad soft shading) with two
    // later fixes: points come in exact mirrored pairs so flat and sloped surfaces stay clean, and
    // a point hidden by something far in front (the classic dark halo around characters) takes
    // the opposite of its mirror instead, as if the surface carried on behind it.
    float SSAOVisibility(float2 g, float depthFlip, float2 pixel, bool fine)
    {
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float z = SceneEyeDepth(g, depthFlip);
        if (z > _ProjectionParams.z * 0.98) return 1.0;
        float fade = saturate((z - _AOFadeStart) / max(_AOFadeEnd - _AOFadeStart, 1e-3));
        if (fade >= 1.0) return 1.0;
        float R = AORadiusMeters();
        float2 res = _ScreenParams.xy;
        float2 radPix = min(0.5 * R / z * proj, 0.15) * res;     // sphere radius in pixels
        float noiseA, noiseB;
        AONoise(pixel, fine, noiseA, noiseB);
        int pairs = AOCount(4.0, 1.0);
        float rot = noiseA * 6.2831853;
        float bias = 0.002 * z + 0.02 * R;
        float occ = 0.0;
        [loop]
        for (int k = 0; k < pairs; k++)
        {
            float cz = (k + 0.5) / pairs;                       // spread through the sphere
            float sz = sqrt(1.0 - cz * cz);
            float a = k * 2.39996323 + rot;
            float f = frac(k * 0.618034 + noiseB);
            float len = 0.2 + 0.8 * f * f;                      // more points near the centre
            float2 offPix = round(float2(cos(a), sin(a)) * sz * len * radPix);   // whole pixels
            float dz = cz * len * R;
            // Point and its mirror: hidden (o) and trusted (w)
            float zp = SceneEyeDepth(g + offPix / res, depthFlip);
            float zm = SceneEyeDepth(g - offPix / res, depthFlip);
            float gp = (z + dz) - zp - bias;
            float gm = (z - dz) - zm - bias;
            float op = gp > 0.0 ? 1.0 : 0.0;
            float om = gm > 0.0 ? 1.0 : 0.0;
            float wp = gp > 0.0 ? 1.0 - saturate(gp / R - 1.0) : 1.0;   // far in front: untrusted
            float wm = gm > 0.0 ? 1.0 - saturate(gm / R - 1.0) : 1.0;
            occ += wp * op + (1.0 - wp) * (wm * (1.0 - om) + (1.0 - wm) * 0.5);
            occ += wm * om + (1.0 - wm) * (wp * (1.0 - op) + (1.0 - wp) * 0.5);
        }
        float vis = saturate(2.0 - 2.0 * occ / (2.0 * pairs));  // half hidden = open
        return lerp(vis, 1.0, fade);
    }

    // GTAO Hybrid: GTAO's slices with a visibility bitmask (Therrien, Levesque & Gilet 2023) instead of
    // two horizon angles, plus RMAO's thickness and distance falloff. Each depth sample along a
    // slice blocks the band of directions between its front face and a back face Thickness
    // further from the camera, so light passes behind thin things (like RMAO) instead of
    // everything below the highest point being dark (GTAO). The bitmask's 32 sectors are spaced
    // evenly in GTAO's cosine-weighted measure, so with a large Thickness and no falloff it
    // integrates exactly what GTAO does: smooth, and small nearby shapes (hair tufts, folds)
    // cast broad soft shadows. Like RMAO, closer occluders count more: a sample's band shrinks
    // by 1 - (distance / Radius)^2, so things further out still shade a little.
    float SliceK(float a, float n)                      // cosine-weighted measure from 0 to a
    {
        return 0.25 * (-cos(2.0 * a - n) + cos(n) + 2.0 * a * sin(n));
    }
    float SliceU(float a, float n, float Ka0, float total)   // 0..1 across the slice's hemisphere
    {
        a = clamp(a, n - 1.5707963, n + 1.5707963);
        float m = a <= 0.0 ? Ka0 - SliceK(a, n) : Ka0 + SliceK(a, n);
        return saturate(m / max(total, 1e-6));
    }
    float SliceCos(float3 dl, float3 axis, float3 V, out float L)   // cos from V on the slice plane
    {
        dl -= axis * dot(dl, axis);
        L = length(dl) + 1e-6;
        return dot(dl, V) / L - 0.03;                   // GTAO's small bias: flat surfaces stay clean
    }

    float GTAOHybridVisibility(float2 g, float depthFlip, float2 pixel, bool fine)
    {
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float z = SceneEyeDepth(g, depthFlip);
        if (z > _ProjectionParams.z * 0.98) return 1.0;
        float fade = saturate((z - _AOFadeStart) / max(_AOFadeEnd - _AOFadeStart, 1e-3));
        if (fade >= 1.0) return 1.0;

        float3 P = ViewPos(g, z, proj);
        float sinDelta;
        float3 N = AONormal(g, P, depthFlip, proj, sinDelta);
        float3 V = normalize(-P);
        float R = AORadiusMeters();
        float thick = AOThicknessMeters();
        float2 radUV = min(0.5 * R / z * proj, 0.15);
        float2 res = _ScreenParams.xy;

        float noiseA, noiseB;
        AONoise(pixel, fine, noiseA, noiseB);
        int slices = AOCount(2.0, 0.6);
        int steps = AOCount(4.0, 0.4);

        float vis = 0.0;
        [loop]
        for (int s = 0; s < slices; s++)
        {
            float phi = (s + noiseA) * (3.14159265 / slices);
            float2 d = float2(cos(phi), sin(phi));
            float3 dirV = float3(d, 0.0);
            float3 ortho = dirV - dot(dirV, V) * V;
            float3 axis = normalize(cross(dirV, V));
            float3 projN = N - axis * dot(N, axis);
            float pl = length(projN) + 1e-6;
            float n = (dot(ortho, projN) >= 0.0 ? 1.0 : -1.0) * FastAcos(saturate(dot(projN, V) / pl));
            float Ka0 = SliceK(n - 1.5707963, n);
            float total = Ka0 + SliceK(n + 1.5707963, n);

            float2 dirUV = d * radUV;
            float minT = 1.0 / max(length(dirUV * res), 1e-3);
            uint bits = 0u;
            [unroll]
            for (int k = 0; k < 2; k++)
            {
                float side = k == 0 ? -1.0 : 1.0;
                [loop]
                for (int j = 0; j < steps; j++)
                {
                    float t = (j + noiseB) / steps;
                    t = max(t * t * 0.85 + 0.15 * t, minT * (j + 1));
                    float2 sg = (floor((g + side * dirUV * t) * res) + 0.5) / res;
                    float3 S = ViewPosAt(sg, depthFlip, proj);
                    float3 Sb = S + normalize(S) * thick;            // back face, further from the camera
                    float Lf, Lb;
                    float cf = SliceCos(S - P, axis, V, Lf);
                    float cb = min(SliceCos(Sb - P, axis, V, Lb), cf);
                    float af = side * FastAcos(clamp(cf, -1.0, 1.0));
                    float ab = side * FastAcos(clamp(cb, -1.0, 1.0));
                    float ulo = SliceU(min(af, ab), n, Ka0, total);
                    float uhi = SliceU(max(af, ab), n, Ka0, total);
                    // RMAO-style falloff: shrink the band toward this side's horizon
                    float span = max(uhi - ulo, 0.0) * saturate(1.0 - (Lf / R) * (Lf / R));
                    if (side > 0.0) ulo = uhi - span; else uhi = ulo + span;
                    uint s0 = (uint)round(ulo * 32.0);
                    uint s1 = (uint)round(uhi * 32.0);
                    if (s1 > s0)
                    {
                        uint cnt = s1 - s0;
                        bits |= (cnt >= 32u ? 0xFFFFFFFFu : ((1u << cnt) - 1u)) << s0;
                    }
                }
            }
            vis += pl * total * (1.0 - countbits(bits) / 32.0);
        }
        // As GTAO: an open surface integrates to ~0.95-0.98 with this few slices
        vis = saturate(vis / slices / 0.95);
        return lerp(vis, 1.0, fade);
    }

    // Cone RMAO: RMAO's rays and hit test, fixed for small nearby shapes (hair tufts, folds).
    // Plain RMAO's few steps bunch up next to the pixel and every ray uses the same step offsets,
    // so a ray steps right over a shape a few cm away and the shadow stays tight to its edge.
    // Here steps spread out more evenly (t^1.5 instead of t^2), each ray gets its own step
    // offsets, and a ray that passes just in front of a surface rising above this one counts
    // as partly blocked, by how close it came relative to a cone that widens with distance
    // (0.3 x the distance). Compared with many-ray RMAO (too slow to run), it gets about twice
    // as close as plain RMAO: wider, darker shadows around small shapes, still RMAO's look.
    float ConeRMAOVisibility(float2 g, float depthFlip, float2 pixel, bool fine)
    {
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float z = SceneEyeDepth(g, depthFlip);
        if (z > _ProjectionParams.z * 0.98) return 1.0;
        float fade = saturate((z - _AOFadeStart) / max(_AOFadeEnd - _AOFadeStart, 1e-3));
        if (fade >= 1.0) return 1.0;

        float3 P = ViewPos(g, z, proj);
        float sinDelta;
        float3 N = AONormal(g, P, depthFlip, proj, sinDelta);
        float R = AORadiusMeters();
        float thick = AOThicknessMeters();

        float noiseA, noiseB;
        AONoise(pixel, fine, noiseA, noiseB);
        int rays = AOCount(4.0, 0.65);
        int steps = AOCount(8.0, 0.35);

        float3 up = abs(N.y) < 0.9 ? float3(0, 1, 0) : float3(1, 0, 0);
        float3 T = normalize(cross(up, N));
        float3 B = cross(N, T);
        float2 res = _ScreenParams.xy;
        float pixM = z / (proj.y * res.y * 0.5);
        float minT = 1.5 * pixM;
        float lift = min(0.01 * z, 0.02 * R);                   // see RayMarchVisibility

        float occ = 0.0;
        [loop]
        for (int r = 0; r < rays; r++)
        {
            float phi = 6.2831853 * (r + noiseA) / rays;
            float xi = frac(noiseB + r * 0.618034) * 0.98 + 0.01;
            float jit = frac(noiseB + r * 0.381966);             // this ray's own step offsets
            float st = sqrt(xi), ct = sqrt(1.0 - xi);
            float3 d = T * (cos(phi) * st) + B * (sin(phi) * st) + N * ct;
            float best = 0.0;
            [loop]
            for (int j = 0; j < steps; j++)
            {
                float tt = (j + 0.5 + (jit - 0.5) * 0.9) / steps;
                float t = max(tt * sqrt(tt) * R, minT);          // t^1.5: less bunched than RMAO
                float3 Q = P + d * t + N * lift;
                if (Q.z < 0.05) break;
                float2 sg = 0.5 + 0.5 * Q.xy * proj / Q.z;
                if (any(sg < 0.0) || any(sg > 1.0)) break;
                sg = (floor(sg * res) + 0.5) / res;
                float3 S = ViewPosAt(sg, depthFlip, proj);
                float behind = Q.z - S.z;
                float3 dS = S - P;
                float dS2 = dot(dS, dS);
                if (dot(dS, N) <= (0.05 + 1.2 * sinDelta) * sqrt(dS2) + pixM || dS2 >= R * R) continue; // not an occluder
                float fall = saturate(1.0 - (t / R) * (t / R));
                if (behind > 0.002 * Q.z)
                {
                    if (behind < thick)                          // passed behind it: blocked
                    {
                        best = max(best, fall);
                        break;
                    }
                }
                else                                             // passed in front: a near miss?
                {
                    float part = saturate(1.0 + behind / max(0.3 * t, 1e-4));
                    best = max(best, part * fall);
                }
            }
            occ += best;
        }
        float vis = 1.0 - occ / rays;
        return lerp(vis, 1.0, fade);
    }

    // The AO method in use
    float AOVisibility(float2 g, float depthFlip, float2 pixel, bool fine)
    {
        int m = AOMethod();
        float v = 1.0;                                  // one exit, so the compiler sees it set
        [branch] if (m == 1)      v = GTAOHybridVisibility(g, depthFlip, pixel, fine);
        else if (m == 2) v = RayMarchVisibility(g, depthFlip, pixel, fine);
        else if (m == 3) v = ConeRMAOVisibility(g, depthFlip, pixel, fine);
        else if (m == 4) v = MSVOVisibility(g, depthFlip, pixel, fine);
        else if (m == 5) v = SAOVisibility(g, depthFlip, pixel, fine);
        else if (m == 6) v = SSAOVisibility(g, depthFlip, pixel, fine);
        else             v = GTAOVisibility(g, depthFlip, pixel, fine);
        return v;
    }

    // Average a value over the pixel's 2x2 block using fine derivatives (no extra pass)
    float QuadAverage(float v, float2 pixel)
    {
        float sx = (((uint)pixel.x & 1u) == 0u) ? 1.0 : -1.0;
        float sy = (((uint)pixel.y & 1u) == 0u) ? 1.0 : -1.0;
        float h = v + 0.5 * sx * ddx_fine(v);
        return h + 0.5 * sy * ddy_fine(h);
    }

    // Full-resolution AO from the AO pass: it stored visibility * 0.5 in the frame's alpha.
    // A 4x4 window holds all 16 slice patterns, so averaging it removes the pattern. Bilinear
    // taps on texel corners each average 2x2 texels: 4 taps cover 4x4 pixels, or 16 taps cover
    // 8x8 in High Quality. Each tap is weighted by depth similarity so AO doesn't bleed across
    // edges. Returns visibility (1 = no occlusion).
    float StoredTap(float2 g, float2 off, float zc, float depthFlip, inout float wsum)
    {
        float2 sg = g + off / _ScreenParams.xy;
        float vis = saturate(PicTap(saturate(sg)).a * 2.0);
        float2 spx = floor(saturate(sg) * _ScreenParams.xy);
        if (spx.y < 0.5 && spx.x < AE_DATA_W && _AEOn > 0.5) vis = 1.0;  // the auto exposure meter's pixels hold data, not AO
        float zt = SceneEyeDepth(sg, depthFlip);
        float w = saturate(1.0 - abs(zt - zc) / (0.05 * zc + 0.02)) + 1e-4;
        wsum += w;
        return vis * w;
    }

    float SmoothStoredAO(float2 g, float depthFlip)
    {
        float zc = SceneEyeDepth(g, depthFlip);
        float sum = 0.0, wsum = 0.0;
        if (AOWideSmoothing())
        {
            [unroll]
            for (int y = 0; y < 4; y++)
            {
                [unroll]
                for (int x = 0; x < 4; x++)
                    sum += StoredTap(g, float2(x * 2.0 - 2.5, y * 2.0 - 2.5), zc, depthFlip, wsum);
            }
        }
        else
        {
            [unroll]
            for (int y = 0; y < 2; y++)
            {
                [unroll]
                for (int x = 0; x < 2; x++)
                    sum += StoredTap(g, float2(x * 2.0 - 0.5, y * 2.0 - 0.5), zc, depthFlip, wsum);
            }
        }
        return sum / wsum;
    }

    // ---------------------------------------------------------------- effects helpers
    // Auto exposure gain: 1 everywhere except in the Lens pass, which sets it before it reads
    // the picture, so its color, bloom, flare and color bounce all see the corrected exposure
    static float gAEGain = 1.0;
    // Camera preview with Auto Exposure on: the meter's 10 pixels (first grab row) carry its
    // result in alpha all the way to the Finish pass (the readout watermark). Their alpha isn't
    // flare light or AO.
    bool AEReadoutOn()
    {
        return _AEOn > 0.5 && _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;
    }
    bool AEMeterPixel(float2 uv, float2 reach)
    {
        float2 px = floor(uv * _ScreenParams.xy);
        return px.y < reach.y && px.x < reach.x;
    }
    // World shaders (video screens above all) sometimes write pixels that aren't numbers, e.g.
    // from the power of a slightly negative color. Alone they're specks, but anything that
    // averages the picture turns every pixel that looks at one black: bokeh-shaped blots in
    // depth of field, dots all around in the AO color bounce. The Clean pass removes them first.
    // Tested on the bits, because the compiler is free to drop isnan().
    bool BadRGB(float3 c)
    {
        return any((asuint(c) & 0x7F800000u) == 0x7F800000u);      // not a number, or infinite
    }

    // The average of the good neighbours (3 x 3), black if there are none
    float3 NeighbourRGB(float2 uv)
    {
        float3 sum = 0;
        float n = 0;
        [unroll]
        for (int y = -1; y <= 1; y++)
        {
            [unroll]
            for (int x = -1; x <= 1; x++)
            {
                float3 c = tex2Dlod(_GrabTexture, float4(saturate(uv + float2(x, y) / _ScreenParams.xy), 0, 0)).rgb;
                if (!BadRGB(c)) { sum += max(c, 0.0); n += 1.0; }
            }
        }
        return sum / max(n, 1.0);
    }

    // For passes that read the first grab, from before the Clean pass
    float3 RawGrab(float2 uv)
    {
        float3 c = tex2Dlod(_GrabTexture, float4(saturate(uv), 0, 0)).rgb;
        [branch]
        if (BadRGB(c)) c = NeighbourRGB(uv);
        return max(c, 0.0);
    }

    float3 SampleGrab(float2 uv)
    {
        return PicTap(min(max(PastMarks(uv), gKeepLo), gKeepHi)).rgb * gAEGain;
    }
    
    // Color bounce for GTAO Hybrid, RMAO and Cone RMAO (screen-space indirect light, SSDO-style): nearby
    // visible surfaces that rise above this one, within the AO Radius, bounce some of
    // their color onto it - a red wall tints the floor beside it. A fixed spiral of
    // taps keeps it smooth (no per-pixel noise). Returns the bounced light to add.
    float3 ColorBounce(float2 g, float depthFlip)
    {
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float z = SceneEyeDepth(g, depthFlip);
        if (z > _ProjectionParams.z * 0.98) return 0;
        float fade = saturate((z - _AOFadeStart) / max(_AOFadeEnd - _AOFadeStart, 1e-3));
        if (fade >= 1.0) return 0;
        float3 P = ViewPos(g, z, proj);
        float sinDelta;
        float3 N = AONormal(g, P, depthFlip, proj, sinDelta);
        float R = AORadiusMeters();
        float2 radUV = min(0.5 * R / z * proj, 0.15);
        int taps = AOCount(8.0, 0.5);
        float3 sum = 0;
        [loop]
        for (int k = 0; k < taps; k++)
        {
            float r = sqrt((k + 0.5) / taps);
            float a = k * 2.39996323;
            float2 sg = g + float2(cos(a), sin(a)) * r * radUV;
            float3 v = ViewPosAt(sg, depthFlip, proj) - P;
            float d2 = dot(v, v);
            float w = saturate(dot(v, N) * rsqrt(d2 + 1e-6)) * saturate(1.0 - d2 / (R * R));
            sum += SampleGrab(sg) * w;
        }
        return sum / taps * (1.0 - fade);
    }
    
    // Soft-knee threshold (same curve as Unity's bloom prefilter)
    float3 Prefilter(float3 c)
    {
        float br = max(c.r, max(c.g, c.b));
        float knee = _BloomThreshold * _BloomKnee + 1e-5;
        float soft = clamp(br - _BloomThreshold + knee, 0, 2 * knee);
        soft = soft * soft / (4 * knee);
        float contrib = max(soft, br - _BloomThreshold) / max(br, 1e-5);
        return c * contrib;
    }
    
    // Lightroom-style post-crop vignette, measured in the visible (letterboxed) frame
    float3 ApplyVignette(float3 col, float2 uv, float2 halfExt, float aspect)
    {
        if (abs(_VigAmount) < 1e-4) return col;
    
        // In the (tilted) frame's own axes, clamped to the frame, so anything popping out
        // over the bars gets the same vignette as the frame edge instead of going dark
        float2 p = clamp(FramePixels(uv) / (halfExt * _ScreenParams.xy), -1.0, 1.0);
        float2 ap = abs(p);
        float fa = (halfExt.x * aspect) / halfExt.y;     // visible frame aspect (w/h)
    
        // Distance from center, normalized so the frame corners are 1
        float d;
        if (_VigRoundness >= 0.0)
        {
            float dEllipse = length(p) * 0.70710678;                         // follows the frame
            float dCircle = length(float2(p.x * fa, p.y)) / length(float2(fa, 1.0)); // true circle
            d = lerp(dEllipse, dCircle, _VigRoundness);
        }
        else
        {
            float n = lerp(2.0, 12.0, -_VigRoundness);                       // toward a rectangle
            d = pow(pow(ap.x, n) + pow(ap.y, n), 1.0 / n) * pow(0.5, 1.0 / n);
        }
    
        float mid = lerp(0.15, 1.15, _VigMidpoint);     // 0 = reaches the center, 1 = corners only
        float w = lerp(0.01, 1.2, _VigFeather);         // 0 = hard edge, 1 = very soft
        float k = smoothstep(mid - w * 0.5, mid + w * 0.5, d) * abs(_VigAmount);
    
        float lum = dot(col, float3(0.2126, 0.7152, 0.0722));
        int style = (int)round(_VigStyle);
    
        if (style == 2) // Paint Overlay: blend toward a flat color (white when lightening)
        {
            float3 target = _VigAmount < 0.0 ? _VigColor.rgb : float3(1, 1, 1);
            return lerp(col, target, k);
        }
    
        // Highlights slider: bright pixels keep more of their brightness when darkening
        float protect = _VigAmount < 0.0 ? smoothstep(0.35, 1.0, lum) * _VigHighlights : 0.0;
        if (style == 0) protect = max(protect, smoothstep(0.6, 2.0, lum) * 0.5); // HP built-in
        k *= 1.0 - protect;
    
        if (_VigAmount < 0.0)
        {
            float3 c = col * exp2(-3.0 * k);            // up to -3 stops, like lowering exposure
            if (style == 1)                             // Color Priority: hold saturation
            {
                float l2 = dot(c, float3(0.2126, 0.7152, 0.0722));
                c = max(lerp(l2.xxx, c, 1.0 + 0.35 * k), 0.0);
            }
            return c;
        }
        // Lighten: push toward white without clipping HDR values that are already bright
        return col + max(1.0 - col, 0.0) * (1.0 - exp2(-2.0 * k));
    }
    
    // ---- White balance + saturation ----
    // Works like a camera's WB setting: the image is assumed to be neutral at 6500 K, and
    // setting a lower Kelvin (e.g. 3200 K tungsten) makes it cooler / bluer, a higher one
    // warmer. Tint + = magenta, - = green. Brightness is kept the same.
    float2 PlanckXY(float T)                          // Kim et al. Planckian locus fit
    {
        T = clamp(T, 1667.0, 25000.0);
        float t1 = 1e3 / T, t2 = t1 * t1, t3 = t2 * t1;
        float x = T <= 4000.0 ? -0.2661239 * t3 - 0.2343589 * t2 + 0.8776956 * t1 + 0.179910
                              : -3.0258469 * t3 + 2.1070379 * t2 + 0.2226347 * t1 + 0.240390;
        float x2 = x * x, x3 = x2 * x;
        float y;
        if (T <= 2222.0)      y = -1.1063814 * x3 - 1.34811020 * x2 + 2.18555832 * x - 0.20219683;
        else if (T <= 4000.0) y = -0.9549476 * x3 - 1.37418593 * x2 + 2.09137015 * x - 0.16748867;
        else                  y =  3.0817580 * x3 - 5.87338670 * x2 + 3.75112997 * x - 0.37001483;
        return float2(x, y);
    }
    
    float3 WhiteRGB(float2 xy)                        // linear sRGB of a white point (Y = 1)
    {
        float3 XYZ = float3(xy.x / xy.y, 1.0, (1.0 - xy.x - xy.y) / xy.y);
        return mul(float3x3( 3.2404542, -1.5371385, -0.4985314,
                            -0.9692660,  1.8760108,  0.0415560,
                             0.0556434, -0.2040259,  1.0572252), XYZ);
    }
    
    // Saturation and Vibrance as Lightroom does them, fitted to the user's Lightroom exports of a colour
    // chart (every slider step within 0.5 to 2 of 255 on average): in the wide ProPhoto colours, with
    // a hidden tone curve taken off first and put back afterwards. Saturation moves the colour away
    // from its brightness, Vibrance from its brightest channel: muted colours most, reds least.
    //   LR_CURVE: that curve at 33 even steps of light^(1/2.2): for Saturation, Vibrance above 0, below 0
    //   LR_BAND:  Vibrance at 17 even steps of how vivid a colour is: how strongly it works, and how much
    //             brighter it makes it; above 0, below 0
    // Straight lines between the steps, so taking the curve off and putting it back cancel out exactly.
    static const float LR_CURVE[99] = {
        0.00000, 0.01218, 0.03420, 0.06322, 0.10886, 0.16118, 0.21291, 0.26791, 0.32439, 0.38048, 0.43770,
        0.49641, 0.55373, 0.60680, 0.65385, 0.69809, 0.73935, 0.77681, 0.80972, 0.83908, 0.86593, 0.89012,
        0.91151, 0.93048, 0.94837, 0.96390, 0.97548, 0.98285, 0.98838, 0.99250, 0.99573, 0.99836, 1.00000,
        0.00000, 0.01001, 0.02431, 0.04144, 0.06286, 0.09262, 0.14860, 0.23875, 0.33737, 0.41844, 0.48174,
        0.54034, 0.59279, 0.63767, 0.67454, 0.70727, 0.73606, 0.76054, 0.78034, 0.79575, 0.80838, 0.81988,
        0.83192, 0.84556, 0.85953, 0.87416, 0.89002, 0.90834, 0.92920, 0.94940, 0.96732, 0.98421, 1.00000,
        0.00000, 0.00030, 0.00119, 0.00924, 0.05967, 0.12047, 0.16558, 0.20803, 0.25129, 0.29858, 0.35349,
        0.41407, 0.47563, 0.53345, 0.58455, 0.63363, 0.67994, 0.72175, 0.75738, 0.78857, 0.81699, 0.84200,
        0.86300, 0.87980, 0.89401, 0.90618, 0.91667, 0.92503, 0.93151, 0.93980, 0.95396, 0.97472, 1.00000 };
    static const float2 LR_BAND[34] = {
        float2(0.69908, 0.00000), float2(0.61727, 0.02339), float2(0.57717, 0.03973), float2(0.54705, 0.05322),
        float2(0.51587, 0.06610), float2(0.48061, 0.07437), float2(0.44088, 0.08045), float2(0.39607, 0.08227),
        float2(0.34172, 0.08244), float2(0.28609, 0.08252), float2(0.24046, 0.08220), float2(0.20350, 0.07893),
        float2(0.16892, 0.07344), float2(0.13139, 0.06722), float2(0.09063, 0.05913), float2(0.04802, 0.04869),
        float2(0.00368, 0.03655), float2(1.20561, 0.00000), float2(1.12104, -0.09036), float2(1.03430, -0.16619),
        float2(0.97210, -0.22390), float2(0.93449, -0.26788), float2(0.89786, -0.30174), float2(0.86216, -0.33098),
        float2(0.82293, -0.33929), float2(0.77910, -0.33784), float2(0.73145, -0.33488), float2(0.67912, -0.32973),
        float2(0.61813, -0.31433), float2(0.55566, -0.29056), float2(0.50093, -0.26267), float2(0.45285, -0.22487),
        float2(0.40893, -0.17566), float2(0.36982, -0.11823) };
    // Puts the curve on: which = 0, 33 or 66
    float LRCurve(float x, int which)
    {
        float t = pow(saturate(x), 1.0 / 2.2) * 32.0;
        int i = min((int)t, 31);
        return pow(saturate(lerp(LR_CURVE[which + i], LR_CURVE[which + i + 1], t - i)), 2.2);
    }
    // Takes it off again
    float LRUncurve(float y, int which)
    {
        float v = pow(saturate(y), 1.0 / 2.2);
        int i = 0;
        [unroll]
        for (int k = 16; k > 0; k /= 2) i += LR_CURVE[which + i + k] <= v ? k : 0;
        i = min(i, 31);
        float a = LR_CURVE[which + i], b = LR_CURVE[which + i + 1];
        return pow(saturate((i + saturate((v - a) / (b - a))) / 32.0), 2.2);
    }
    // On the brightest and darkest channel; the middle one keeps its place between them
    float3 LRTone(float3 x, int which, bool on)
    {
        x = max(x, 0.0);
        float mx = max(x.r, max(x.g, x.b)), mn = min(x.r, min(x.g, x.b));
        float a = on ? LRCurve(mx, which) : LRUncurve(mx, which);
        float b = on ? LRCurve(mn, which) : LRUncurve(mn, which);
        return b + (a - b) * saturate((x - mn) / max(mx - mn, 1e-9));
    }
    float3 LRVibrance(float3 x, float v)
    {
        float mx = max(x.r, max(x.g, x.b)), mn = min(x.r, min(x.g, x.b));
        float t = saturate(1.0 - mn / max(mx, 1e-9)) * 16.0;
        int i = min((int)t, 15);
        int o = v > 0.0 ? 0 : 17;
        float2 kd = lerp(LR_BAND[o + i], LR_BAND[o + i + 1], t - i);
        float much = abs(v), f;
        if (v > 0.0)
        {
            float d = max(mx - mn, 1e-9);                         // hue: red 0, yellow 1 ... magenta 5
            float hue = mx == x.r ? (x.g - x.b) / d : (mx == x.g ? (x.b - x.r) / d + 2.0 : (x.r - x.g) / d + 4.0);
            float off = hue - 0.04751;
            off = abs(off - 6.0 * round(off / 6.0));
            float red = saturate(1.0 - off / 1.03374);
            red = saturate(red * red * (3.0 - 2.0 * red) * 1.40134);
            f = 1.0 / max(1.0 - much * kd.x * (1.0 - 0.36167 * red), 0.05);
        }
        else f = max(1.0 - much * kd.x, 0.0);
        float3 y = mx * (1.0 + (x / max(mx, 1e-9) - 1.0) * f);
        return max(y * (1.0 + kd.y * pow(much, v > 0.0 ? 0.85482 : 1.07561)), 0.0);
    }
    // sat, vib: -1 .. +1. The exports' brightest colours had 0.887 of white in ProPhoto; past that the
    // fitted curve is a guess (it turned bright skin orange). Brighter colours, also those beyond
    // white, are treated as the same colour at that brightness and made as bright again.
    #define LR_TOP 0.887
    float3 ApplySatVib(float3 col, float sat, float vib)
    {
        float up = exp2(_CamExposure);                            // 1 = the camera's white
        float3 c = max(col, 0.0) * up;
        float3 a = mul(float3x3(0.529346, 0.330073, 0.140581, 0.098374, 0.873461, 0.028165, 0.016883, 0.117672, 0.865444), c);
        float over = max(max(a.r, max(a.g, a.b)) / LR_TOP, 1.0);
        a /= over;
        [branch]
        if (abs(sat) > 1e-4)
        {
            float3 x = LRTone(a, 0, false);
            float lum = dot(x, float3(0.29309, 0.71771, -0.01081));
            a = LRTone(lum + (x - lum) * (1.0 + sat), 0, true);
        }
        [branch]
        if (abs(vib) > 1e-4)
        {
            int which = vib > 0.0 ? 33 : 66;
            a = LRTone(LRVibrance(LRTone(a, which, false), vib), which, true);
        }
        c = clamp(mul(float3x3(2.034076, -0.727334, -0.306742, -0.228813, 1.231730, -0.002917, -0.008570, -0.153287, 1.161856), a * over), 0.0, max(max(c.r, max(c.g, c.b)), 1.0));
        return c / up;
    }
    
    // Dehaze as Lightroom does it, fitted to the user's Lightroom exports of three test pictures (about 4
    // of 255 off on average). In the same colours as Saturation: ProPhoto, the hidden tone curve off.
    // Haze lifts the darkest colour channel of everything toward the haze colour (the brightest spots of
    // the picture), so that channel tells how much haze is in front of a pixel. + takes it back out, - adds
    // more where there is some already, so black stays black.
    // The haze map is worked out small, in three passes that only write alpha, in the last rows of the
    // frame (the flare's tiles stay out of them), next to the grabs Depth of Field needs anyway:
    //   Haze Cells    90 rows of cells: average (.. ^ 0.45) and minimum of red, green and blue
    //   Haze Fit      the haze colour; and per 2 x 2 cells how the darkest channel follows the brightness
    //                 around there: haze = a x brightness + b (a guided filter, so edges stay sharp)
    //   Haze Smooth   a and b averaged over the neighbours
    // The Finish pass reads a and b between the cells and uses them with each pixel's own brightness.
    #define HAZE_G 0.45
    #define HAZE_BOX 5                  // how far around: 11 x 11 of the 2 x 2 cells, a quarter of the frame height
    static const float3 HAZE_LUM = float3(0.2881, 0.7118, 0.0001);
    // What - leaves of a colour's distance from the haze colour, at 9 even steps of sqrt(haze): at -50, at -100
    static const float2 HAZE_MINUS[9] = {
        float2(1.0000, 1.0000), float2(0.9711, 0.8886), float2(0.9004, 0.7229), float2(0.8242, 0.4902), float2(0.7324, 0.2998),
        float2(0.6473, 0.1191), float2(0.5646, 0.0439), float2(0.5232, 0.0000), float2(0.4818, 0.0000) };
    bool SSRViewOn();
    bool FlareActive();
    bool HazeOn() { return abs(_Dehaze) > 1e-4 && FxOn() && _Calib <= 0.05 && !HDRPhotoOn() && !SSRViewOn(); }
    struct HazeGrid
    {
        float c;                // a cell's size in pixels
        float2 n, h;            // how many cells, and how many 2 x 2 cells
        float y0;               // the map's first row
    };
    HazeGrid HazeLayout()
    {
        HazeGrid G;
        G.c = max(_ScreenParams.y / 90.0, 6.1);
        G.n = ceil(_ScreenParams.xy / G.c - 0.01);
        G.h = ceil(G.n * 0.5);
        G.y0 = _ScreenParams.y - G.n.y;
        return G;
    }
    float HazeRows() { return HazeOn() ? HazeLayout().n.y + 1.0 : 0.0; }     // rows of alpha it needs
    // Light as a share of the camera's white -> the colours Dehaze works in, and back
    float3 HazeSpace(float3 c)
    {
        return LRTone(mul(float3x3(0.529346, 0.330073, 0.140581, 0.098374, 0.873461, 0.028165, 0.016883, 0.117672, 0.865444), saturate(c)), 0, false);
    }
    float3 HazeSpaceBack(float3 x)
    {
        return saturate(mul(float3x3(2.034076, -0.727334, -0.306742, -0.228813, 1.231730, -0.002917, -0.008570, -0.153287, 1.161856), LRTone(x, 0, true)));
    }
    float HazeAlpha(float2 px) { return tex2Dlod(_GrabTexture, float4(px / _ScreenParams.xy, 0, 0)).a; }
    // The haze colour (to the power of HAZE_G), as bytes in the row under a and b: 90, 3 x 2 bytes, check
    uint HazeByte(uint k, float3 s)
    {
        uint3 v = (uint3)round(saturate(s) * 65535.0);
        uint b = 90u;
        if (k == 1u) b = v.r >> 8;
        if (k == 2u) b = v.r & 255u;
        if (k == 3u) b = v.g >> 8;
        if (k == 4u) b = v.g & 255u;
        if (k == 5u) b = v.b >> 8;
        if (k == 6u) b = v.b & 255u;
        if (k == 7u) b = 165u ^ (v.r >> 8) ^ (v.r & 255u) ^ (v.g >> 8) ^ (v.g & 255u) ^ (v.b >> 8) ^ (v.b & 255u);
        return b;
    }
    bool HazeColor(HazeGrid G, out float3 s)
    {
        uint b[8];
        [unroll]
        for (uint k = 0u; k < 8u; k++) b[k] = (uint)round(saturate(HazeAlpha(float2(k + 0.5, G.y0 + G.h.y + 0.5))) * 255.0 - 0.25);
        s = float3((b[1] << 8) | b[2], (b[3] << 8) | b[4], (b[5] << 8) | b[6]) / 65535.0;
        return b[0] == 90u && b[7] == HazeByte(7u, s);
    }
    // One of the six tiles of cells, between four cells (the middle of 2 x 2 cells)
    float HazeCells(HazeGrid G, float2 cell, float tile)
    {
        float2 p = clamp(2.0 * cell + 1.0, 0.5, G.n - 0.5);
        return HazeAlpha(float2(tile * G.n.x + p.x, G.y0 + p.y));
    }
    // The haze colour, picked as Lightroom does it (from the user's exports with coloured lights): the 0.2% of
    // the frame whose darkest channel is brightest, so strongly coloured lights don't count. Lightroom takes
    // these spots' own colour: a cyan, pale blue, pink or warm white light coming into view turns the whole
    // picture toward the opposite colour. _DehazeTint does the same; without it, a gray just as bright.
    float3 HazeFindColor(HazeGrid G)
    {
        float4 bin[128];                                          // by the darkest channel, 0.2 .. 1
        [unroll]
        for (int k = 0; k < 128; k++) bin[k] = 0.0;
        [loop]
        for (float y = 0.0; y < G.h.y; y += 1.0)
        {
            [loop]
            for (float x = 0.0; x < G.h.x; x += 8.0)
            {
                float4 v[8];
                [unroll]
                for (int i = 0; i < 8; i++)
                {
                    float2 at = float2(x + i, y);
                    v[i] = float4(HazeCells(G, at, 0.0), HazeCells(G, at, 1.0), HazeCells(G, at, 2.0), x + i < G.h.x ? 1.0 : 0.0);
                }
                [unroll]
                for (int q = 0; q < 8; q++) bin[(uint)(saturate(min(v[q].r, min(v[q].g, v[q].b)) * 1.25 - 0.25) * 127.0)] += float4(v[q].rgb * v[q].a, v[q].a);
            }
        }
        float need = max(0.002 * G.h.x * G.h.y, 1.0), got = 0.0;
        float3 sum = 0.0;
        [loop]
        for (int m = 127; m >= 0; m--)
        {
            float take = min(bin[m].a, need - got);
            if (take > 0.0)
            {
                sum += bin[m].rgb * (take / bin[m].a);
                got += take;
            }
        }
        float3 s = max(sum / need, 0.0);
        if (_DehazeTint < 0.5) s = pow(dot(pow(s, 1.0 / HAZE_G), HAZE_LUM), HAZE_G).xxx;
        return clamp(s, 0.25975, 1.0);                            // (0.05 of white at least)
    }

    // The three passes' vertex shader: just the rows they fill. Nothing at all while Dehaze is 0.
    struct v2fHaze
    {
        float4 pos : SV_POSITION;
        float4 grabPos : TEXCOORD0;
        float4 screenPos : TEXCOORD1;
        nointerpolation float3 color : TEXCOORD2;
        UNITY_VERTEX_OUTPUT_STEREO
    };
    v2fHaze HazeVert(appdata v, int step)
    {
        v2f b = vert(v);
        v2fHaze o;
        UNITY_INITIALIZE_OUTPUT(v2fHaze, o);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
        o.pos = float4(0, 0, 0, 0);
        o.grabPos = b.grabPos;
        o.screenPos = b.screenPos;
        o.color = 0.0;
        [branch]
        if (HazeOn() && b.pos.w > 0.0)
        {
            HazeGrid G = HazeLayout();
            float2 size = step == 0 ? float2(6.0 * G.n.x, G.n.y) : (step == 1 ? float2(max(2.0 * G.h.x, 8.0), G.h.y + 1.0) : float2(4.0 * G.h.x, G.h.y));
            float2 g = (float2(0.0, G.y0) + v.uv * size) / _ScreenParams.xy;
            float4 top = ComputeGrabScreenPos(float4(0.0, 1.0, 0.5, 1.0));       // does the grab's v go up the target?
            o.pos = float4(g.x * 2.0 - 1.0, (g.y * 2.0 - 1.0) * (top.y > 0.5 ? 1.0 : -1.0), 0.5, 1.0);
            o.grabPos = ComputeGrabScreenPos(o.pos);
            o.screenPos = ComputeScreenPos(o.pos);
            if (step == 1) o.color = HazeFindColor(G);
        }
        return o;
    }
    v2fHaze vertHazeCells(appdata v)  { return HazeVert(v, 0); }
    v2fHaze vertHazeFit(appdata v)    { return HazeVert(v, 1); }
    v2fHaze vertHazeSmooth(appdata v) { return HazeVert(v, 2); }

    float HazeCellsPass(float2 uv)
    {
        HazeGrid G = HazeLayout();
        float2 q = floor(uv * _ScreenParams.xy) - float2(0.0, floor(G.y0 + 0.5));
        float tile = floor((q.x + 0.5) / G.n.x);
        float2 mid = (float2(q.x - tile * G.n.x, q.y) + 0.5) * G.c;
        bool low = tile > 2.5;
        int ch = (int)(low ? tile - 3.0 : tile);
        // Averages: 4 x 4 looks in the cell. Minimum: 8 x 8 looks over 3 x 3 cells, each between four pixels
        int K = low ? 8 : 4;
        float wide = low ? 3.0 * G.c : G.c;
        float up = exp2(_CamExposure), sum = 0.0, least = 1.0;
        [loop]
        for (int k = 0; k < K * K; k++)
        {
            float2 at = mid + ((float2((uint)k % (uint)K, (uint)k / (uint)K) + 0.5) / K - 0.5) * wide;
            float3 x = HazeSpace(SampleGrab(clamp(at / _ScreenParams.xy, 0.0, 1.0)) * up);
            float v = ch == 0 ? x.r : (ch == 1 ? x.g : x.b);
            least = min(least, v);
            sum += low ? 0.0 : pow(max(v, 0.0), HAZE_G);
        }
        return saturate(low ? pow(max(least, 0.0), HAZE_G) : sum / (K * K));
    }

    float HazeFitPass(float2 uv, float3 s)
    {
        HazeGrid G = HazeLayout();
        float2 q = floor(uv * _ScreenParams.xy) - float2(0.0, floor(G.y0 + 0.5));
        float r = 0.0;
        [branch]
        if (q.y >= G.h.y) r = q.x < 7.5 ? (HazeByte((uint)q.x, s) + 0.25) / 255.0 : 0.0;
        else
        {
            bool isB = q.x >= G.h.x;
            float2 cell = float2(isB ? q.x - G.h.x : q.x, q.y);
            float4 m = 0.0;                                       // brightness, darkest, their product, brightness squared
            [loop]
            for (int j = -HAZE_BOX; j <= HAZE_BOX; j++)
            {
                [loop]
                for (int i = -HAZE_BOX; i <= HAZE_BOX; i++)
                {
                    float2 at = clamp(cell + float2(i, j), 0.0, G.h - 1.0);
                    float2 rg = saturate(float2(HazeCells(G, at, 0.0), HazeCells(G, at, 1.0)) / s.rg);
                    float3 lo = float3(HazeCells(G, at, 3.0), HazeCells(G, at, 4.0), HazeCells(G, at, 5.0)) / s;
                    float lum = dot(rg, HAZE_LUM.rg), dark = min(1.0, min(lo.r, min(lo.g, lo.b)));
                    m += float4(lum, dark, lum * dark, lum * lum);
                }
            }
            m /= (2.0 * HAZE_BOX + 1.0) * (2.0 * HAZE_BOX + 1.0);
            // (thin dark lines before something bright could ask for any slope: held to what the bytes can hold)
            float a = clamp((m.z - m.x * m.y) / (max(m.w - m.x * m.x, 0.0) + 0.001), -0.5, 1.0);
            r = isB ? (m.y - a * m.x + 1.0) / 2.5 : (a + 0.5) / 1.5;
        }
        return saturate(r);
    }

    // a and b in two bytes each, in tiles of their own. High and low byte can be read between
    // texels separately: v = (256 high + low) / 65535 holds for the blends as well.
    float HazeSmoothPass(float2 uv)
    {
        HazeGrid G = HazeLayout();
        float2 q = floor(uv * _ScreenParams.xy) - float2(0.0, floor(G.y0 + 0.5));
        float tile = floor((q.x + 0.5) / G.h.x);
        float2 cell = float2(q.x - tile * G.h.x, q.y);
        float from = tile > 1.5 ? G.h.x : 0.0, sum = 0.0;
        [loop]
        for (int j = -HAZE_BOX; j <= HAZE_BOX; j++)
        {
            [loop]
            for (int i = -HAZE_BOX; i <= HAZE_BOX; i++)
                sum += HazeAlpha(clamp(cell + float2(i, j), 0.0, G.h - 1.0) + 0.5 + float2(from, G.y0));
        }
        uint v = (uint)round(saturate(sum / ((2.0 * HAZE_BOX + 1.0) * (2.0 * HAZE_BOX + 1.0))) * 65535.0);
        bool high = tile < 0.5 || abs(tile - 2.0) < 0.5;
        return (high ? v >> 8 : v & 255u) / 255.0;
    }

    // Only for the Rescue pass and frames without an alpha channel: the haze around a pixel straight from
    // the picture, 0..1: the darkest channel, averaged over 1.2% of the frame height (16 taps on a
    // golden-angle spiral), neighbours counting less the more theirs differs.
    float DehazeDark(float2 uv, float white)
    {
        const float golden = 2.39996323;
        float aspect = _ScreenParams.x / _ScreenParams.y;
        float3 c = SampleGrab(uv);
        float acc = min(c.r, min(c.g, c.b)) / white, wsum = 1.0;
        float L0 = log2(max(acc, 1e-4));
        [loop]
        for (int k = 1; k <= 16; k++)
        {
            float f = (k - 0.5) / 16.0;
            float ang = k * golden;
            float2 off = float2(cos(ang) / aspect, sin(ang)) * (sqrt(f) * 0.012);
            float3 n = SampleGrab(uv + off);
            float d = min(n.r, min(n.g, n.b)) / white;
            float dl = (log2(max(d, 1e-4)) - L0) / 0.35;
            float w = exp(-2.0 * f) * exp(-0.5 * dl * dl);
            acc += w * d;
            wsum += w;
        }
        return saturate(acc / wsum);
    }

    // The haze is read off the grab, before the flare is added: flare light isn't haze.
    float3 ApplyDehaze(float3 col, float2 uvG)
    {
        float up = exp2(_CamExposure);                             // 1 = the camera's white
        float3 c = max(col, 0.0) * up;
        float3 x = HazeSpace(c), A = 1.0, s = 1.0;
        float haze = 0.0;
        HazeGrid G = HazeLayout();
        bool map = false;
        [branch] if (gPic == 0) map = HazeColor(G, s);
        [branch]
        if (map)
        {
            float2 p = clamp(uvG * _ScreenParams.xy / (2.0 * G.c), 0.5, G.h - 0.5) + float2(0.0, G.y0);
            float4 v = float4(HazeAlpha(p), HazeAlpha(p + float2(G.h.x, 0.0)), HazeAlpha(p + float2(2.0 * G.h.x, 0.0)), HazeAlpha(p + float2(3.0 * G.h.x, 0.0)));
            float2 ab = float2(dot(v.xy, float2(256.0, 1.0)), dot(v.zw, float2(256.0, 1.0))) * (255.0 / 65535.0);
            A = pow(max(s, 0.0), 1.0 / HAZE_G);
            float3 own = x;
            [branch] if (FlareActive()) own = HazeSpace(SampleGrab(uvG) * up);
            own = pow(saturate(own / A), HAZE_G);
            haze = pow(saturate((ab.x * 1.5 - 0.5) * dot(own, HAZE_LUM) + ab.y * 2.5 - 1.0), 1.0 / HAZE_G);
        }
        else haze = HazeSpace(DehazeDark(uvG, 1.0 / up).xxx).g;
        float much = abs(_Dehaze), k;
        if (_Dehaze > 0.0) k = 1.0 / max(1.0 - much * (1.158 - 0.284 * much) * haze, 0.03);    // 51% of the haze gone at +50, 87% at +100
        else
        {
            float at = sqrt(haze) * 8.0;
            int i = min((int)at, 7);
            float2 r = lerp(HAZE_MINUS[i], HAZE_MINUS[i + 1], at - i);                          // (a parabola through 0, -50 and -100)
            k = max(1.0 + much * (4.0 * r.x - r.y - 3.0) + much * much * (2.0 + 2.0 * r.y - 4.0 * r.x), 0.0);
        }
        // What's beyond white stays as far beyond it
        return (HazeSpaceBack(A + (x - A) * k) + (c - saturate(c))) / up;
    }

    // Contrast around mid gray: scales each pixel's distance from 18% gray in stops, like a
    // film-style S curve but without clipping HDR values. Mid gray follows Exposure Match.
    float3 ApplyContrast(float3 col)
    {
        float pivot = 0.18 * exp2(-_CamExposure);
        float lum = dot(col, float3(0.2126, 0.7152, 0.0722));
        if (lum <= 1e-6) return col;
        float k = exp2(_Contrast * 0.6);                 // +100 = x1.5 stops, -100 = x0.66
        float newLum = pivot * pow(lum / pivot, k);
        return col * (newLum / lum);
    }
    
    // Lightroom-style Highlights / Shadows / Whites / Blacks, worked in a gamma-2.2 scale where
    // 1 = the camera's white (follows Exposure Match). Colors keep their hue and saturation.
    //
    // Highlights and Shadows are LOCAL, like Lightroom's: the curve is applied to each area's
    // surrounding brightness (an edge-aware blur), and the same lift goes to every pixel in
    // it, so texture and fine detail keep their contrast instead of being flattened.
    // Whites and Blacks set the end points per pixel. -Whites also pulls slightly blown areas
    // back into range.
    float ToneBand(float v, float a, float b, float c, float d)
    {
        return smoothstep(a, b, v) * (1.0 - smoothstep(c, d, v));
    }

    // Surrounding brightness / this pixel's brightness, from the grab (before color).
    // Edge-aware: neighbours more than about a stop brighter or darker count less, so a bright
    // window doesn't darken the wall next to it (no halos). 32 taps on a golden-angle spiral
    // out to 4% of the frame height.
    float LocalBaseRatio(float2 uv)
    {
        const float3 LUMA = float3(0.2126, 0.7152, 0.0722);
        const float golden = 2.39996323;
        float aspect = _ScreenParams.x / _ScreenParams.y;
        float L0 = log2(max(dot(SampleGrab(uv), LUMA), 1e-5));
        float acc = L0, wsum = 1.0;
        [loop]
        for (int t = 1; t <= 32; t++)
        {
            float f = (t - 0.5) / 32.0;
            float rad = sqrt(f) * 0.04;
            float ang = t * golden;
            float2 off = float2(cos(ang) / aspect, sin(ang)) * rad;
            float L = log2(max(dot(SampleGrab(uv + off), LUMA), 1e-5));
            float d = L - L0;
            float w = exp(-2.0 * f) * exp(-0.5 * d * d);
            acc += w * L;
            wsum += w;
        }
        return exp2(acc / wsum - L0);
    }

    // scale the color to a new brightness; near black (where scaling would blow up noise)
    // add gray instead
    float3 ScaleLum(float3 col, float lum, float newLum)
    {
        float r = min(newLum / max(lum, 1e-6), 4.0);
        return max(col * r + (newLum - lum * r), 0.0);
    }

    float3 ApplyTone(float3 col, float2 uvG)
    {
        const float3 LUMA = float3(0.2126, 0.7152, 0.0722);
        float white = exp2(-_CamExposure);
        float lum = dot(col, LUMA);

        if (abs(_ToneHighlights) + abs(_ToneShadows) > 1e-4)
        {
            float base = lum * LocalBaseRatio(uvG);               // surroundings, current colors
            float vb = pow(max(base / white, 0.0), 1.0 / 2.2);
            float vb2 = vb + 0.10 * _ToneShadows    * ToneBand(vb, 0.0, 0.25, 0.25, 0.7)
                           + 0.10 * _ToneHighlights * ToneBand(vb, 0.35, 0.75, 0.85, 2.0);
            float gain = pow(max(vb2, 0.0), 2.2) * white / max(base, 1e-6);
            float newLum = lum * min(gain, 16.0);
            col = ScaleLum(col, lum, newLum);
            lum = newLum;
        }

        if (abs(_ToneWhites) + abs(_ToneBlacks) > 1e-4)
        {
            float v = pow(max(lum / white, 0.0), 1.0 / 2.2);
            float dv = 0.10 * _ToneBlacks * (1.0 - smoothstep(0.0, 0.35, v))
                     + 0.10 * _ToneWhites * smoothstep(0.6, 1.0, v);
            col = ScaleLum(col, lum, pow(max(v + dv, 0.0), 2.2) * white);
        }
        return col;
    }

    float3 ApplyColor(float3 col, float2 uvG)
    {
        if (abs(_Dehaze) > 1e-4) col = ApplyDehaze(col, uvG);
        if (abs(_WBTemp01 - 0.5) > 1e-4 || abs(_WBTint) + abs(_WBExtraR) + abs(_WBExtraB) > 1e-4)
        {
            // Tint: the camera assumes a greener (+) or more magenta (-) light than the Kelvin
            // alone, 0.4 stops of green per unit, so + turns the picture magenta. Done as a
            // green-channel scale so it stays valid at any strength and temperature.
            float3 lightWhite = WhiteRGB(PlanckXY(DialToKelvin(_WBTemp01)));
            lightWhite.g *= exp2(0.4 * _WBTint);
            float3 gain = WhiteRGB(PlanckXY(6500.0)) / max(lightWhite, 1e-3);
            // Light no Kelvin and Tint can describe (a deep blue or amber world): red and blue
            // against green directly
            gain *= exp2(float3(_WBExtraR, 0.0, _WBExtraB));
            gain /= dot(gain, float3(0.2126, 0.7152, 0.0722));
            col *= gain;
        }
        if (abs(_Contrast) > 1e-4) col = ApplyContrast(col);
        if (abs(_ToneHighlights) + abs(_ToneShadows) + abs(_ToneWhites) + abs(_ToneBlacks) > 1e-4)
            col = ApplyTone(col, uvG);
        [branch]
        if (max(abs(_Saturation - 1.0), abs(_Vibrance)) > 1e-4)
            col = ApplySatVib(col, _Saturation - 1.0, _Vibrance);
        return col;
    }
    
    // ---- Metering: false color + zebras, on the camera preview only ----
    // Measured like a camera monitor: linear -> Rec.709 signal, then luma in percent.
    // Runs before the bars are drawn, so the letterbox bars are never measured or flagged.
    float3 Rec709Encode(float3 L)
    {
        L = max(L, 0.0);
        float3 lo = 4.5 * L;
        float3 hi = 1.099 * pow(L, 0.45) - 0.099;
        return lerp(lo, hi, step(0.018, L));
    }
    
    float3 Srgb8(float r, float g, float b)          // 0..255 display color -> linear
    {
        return GammaToLinearSpace(float3(r, g, b) / 255.0);
    }
    
    float3 HueToRgb(float h)                          // fully saturated hue, h in 0..1
    {
        float3 k = saturate(abs(frac(h + float3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0);
        return k;
    }
    
    float3 ApplyMetering(float3 col, float2 uv)
    {
        bool preview = _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;  // never on capture
        if (!preview) return col;
        int fc = (int)round(_FalseColor);
        if (fc == 0 && _ZebraHigh < 0.5 && _ZebraLow < 0.5) return col;
    
        // VRChat applies the camera's Exposure AFTER LensFX. Measure as if it were already
        // applied, and pre-divide the overlay colors so they look right after it is.
        float gain = exp2(_CamExposure);
        float invGain = 1.0 / gain;
        float3 enc = Rec709Encode(col * gain);
        float y = dot(enc, float3(0.2126, 0.7152, 0.0722));   // Rec.709 luma of the signal
        float pct = y * 100.0;
    
        if (fc == 1)
        {
            // ARRI ALEXA false color: flagged bands in color, everything else in grayscale
            float3 c = GammaToLinearSpace(saturate(y).xxx);
            if      (pct < 2.5)                c = Srgb8(174, 0, 221);   // purple: black clip
            else if (pct < 4.0)                c = Srgb8(0, 0, 221);     // blue: just above black clip
            else if (pct >= 38.0 && pct < 42.0) c = Srgb8(0, 223, 0);    // green: 18% gray
            else if (pct >= 52.0 && pct < 56.0) c = Srgb8(255, 204, 255);// pink: +1 stop, skin
            else if (pct >= 97.0 && pct < 99.0) c = Srgb8(221, 221, 0);  // yellow: just below clip
            else if (pct >= 99.0)              c = Srgb8(228, 0, 0);     // red: white clip
            col = c * invGain;
        }
        else if (fc == 2)
        {
            // Rainbow: 0% violet -> blue -> cyan -> green -> yellow -> orange -> 100% red,
            // anything over 100% (HDR beyond white) shows white
            float3 c = HueToRgb(lerp(0.8, 0.0, saturate(y)));
            c = GammaToLinearSpace(c);
            if (pct > 100.0) c = float3(1, 1, 1);
            col = c * invGain;
        }
    
        // Zebras: crawling diagonal stripes in screen pixels, scaled to the resolution
        float2 pix = uv * _ScreenParams.xy;
        float period = max(2.0, _ZebraWidth * 2.0 * _ScreenParams.y / 1080.0);
        float t = _Time.y * _ZebraSpeed;
        if (_ZebraHigh > 0.5 && pct >= _ZebraHighLevel)
        {
            if (frac((pix.x + pix.y) / period + t) < 0.5) col = float3(0, 0, 0);   // dark stripes on bright
        }
        if (_ZebraLow > 0.5 && pct <= _ZebraLowLevel)
        {
            if (frac((pix.x - pix.y) / period + t) < 0.5) col = Srgb8(0, 200, 255) * invGain; // light stripes on dark
        }
        return col;
    }


    // ---------------------------------------------------------------- anamorphic flare
    // Horizontal (or angled) streaks, or 4 / 6-point stars, from bright lights, like an
    // anamorphic lens. Avatars can't make smaller render targets, but the frame's alpha is free
    // once the AO in it has been read, so the streaks are worked out in small there, in a corner
    // of it, one small picture ("tile") per arm (and color):
    //   Lens pass:   the bright parts, averaged into the tiles (tents, so nothing flickers)
    //   Streak pass: the long streak, along each tile, exponential falloff
    //   Finish pass: enlarges the tiles again, blurred across by the Thickness (a few reads)
    // A tile lies along its arm: a texel is fl pixels long and only fc pixels wide, so thin
    // streaks stay thin. (Up to Build 164 every pixel did all of it: 130 to 750 reads each.)
    // If the frame has no alpha channel, a grainier one-step version is used.
    #define FLARE_MAX_FL 24.0

    // Intensity dial -> brightness, cubed so the low end is fine-grained:
    // dial 100% = 1, 79% = 0.5, 33% = 0.035 (the default), 22% = 0.01, 10% = 0.001, 5% = 0.0001
    float FlareGain() { float d = saturate(_FlareIntensity01); return d * d * d; }
    bool FlareActive() { return _FlareOn > 0.5 && FlareGain() > 1e-7; }

    float FlareWhite() { return exp2(-_CamExposure); }                    // what the camera shows as white
    float FlareThreshold() { return FlareWhite() * exp2(4.0 * _FlareThreshold01 - 2.0); }   // 25%..400%
    float FlareLengthPx() { return _ScreenParams.x * 0.03 * exp2(_FlareLength01 * 5.0589); } // 3%..100%

    // Shape: 1 direction (anamorphic streak), 2 (four-point star) or 3 (six-point star); each
    // direction is a line through the light, i.e. two points of the star
    int FlareArms() { return 1 + (int)round(clamp(_FlareShape, 0.0, 2.0)); }
    // Falloff along each arm: exp(-k t / Length), k = 0.75 (even) .. 3 (normal) .. 12 (sharp core)
    // Thickness: a blur across the streak, 0 .. 3% of the frame height wide (squared dial, so
    // the low end is fine). Spreading the light dims it, so once it's wider than 0.4% of the
    // frame it's partly made up for (square root): wider and softer rather than fading away.
    float FlareThicknessPx() { float t = saturate(_FlareThickness01); return _ScreenParams.y * 0.03 * t * t; }
    float FlareThicknessGain(float widthPx) { return sqrt(max(1.0, widthPx / max(0.004 * _ScreenParams.y, 1.0))); }

    float FlareFalloffK() { return 3.0 * exp2(4.0 * saturate(_FlareFalloff01) - 2.0); }

    // Direction of arm k in pixels; the Angle rotates the whole star. upSign makes positive
    // angles turn counterclockwise on screen.
    float2 FlareDir(float upSign, int k, int n)
    {
        float a = (_FlareAngle01 - 0.5) * 3.14159265 + k * 3.14159265 / n;
        return float2(cos(a), sin(a) * upSign);
    }
    // Alpha holds one number, so a star's arms each have a tile of their own, and with Neutral
    // Color so do red, green and blue. FlareSets() = how many tiles there are (arms, or arms x 3
    // colors); set k is arm FlareSetArm(k), color FlareSetChan(k) (-1 = brightness only, tinted
    // later).
    bool FlareNeutral() { return _FlareNeutral > 0.5; }
    int FlareSets() { return FlareArms() * (FlareNeutral() ? 3 : 1); }
    int FlareSetArm(int k) { return FlareNeutral() ? (int)((uint)k / 3u) : k; }
    int FlareSetChan(int k) { return FlareNeutral() ? (int)((uint)k % 3u) : -1; }

    // Where the tiles are and how small. The same in all three passes.
    struct FlareMap
    {
        float fl, fc;           // pixels per texel, along and across the arm (whole numbers)
        float ha, hc;           // half a tile, in texels
        float hw;               // half-width of the Thickness blur, in texels
        float cols;             // tiles side by side
        bool flip;              // wide frames: a tile's columns run across the arm
        float2 tile;            // a tile's size, in pixels of the frame
        float2 mid;             // the frame's middle (a whole pixel)
    };
    #define FLARE_ROW0 2.0      // the first rows of alpha belong to Auto Exposure
    FlareMap FlareLayout()
    {
        float2 res = _ScreenParams.xy;
        int arms = FlareArms();
        float sets = FlareSets();
        FlareMap M;
        M.mid = floor(res * 0.5);
        M.flip = res.x >= res.y;
        float2 h = ceil(res * 0.5);
        float haze = HazeRows();                                 // the last rows are Dehaze's
        float A = 1.0, C = 1.0;                                  // the frame, seen along and across the arms
        [loop]
        for (int k = 0; k < arms; k++)
        {
            float2 d = abs(FlareDir(1.0, k, arms));
            A = max(A, d.x * h.x + d.y * h.y);
            C = max(C, d.y * h.x + d.x * h.y);
        }
        float L = FlareLengthPx(), width = FlareThicknessPx();
        float hw = 0.5 * width + 0.5;
        float fade = L / FlareFalloffK();
        M.fl = clamp(round(L / 64.0), 1.0, FLARE_MAX_FL);
        M.fc = clamp(floor(width / 6.0), sets > 1.5 ? 2.0 : 1.0, 12.0);
        M.ha = 1.0; M.hc = 1.0; M.cols = 1.0; M.tile = float2(1.0, 1.0);
        bool fits = false;
        [loop]
        for (int t = 0; t < 40 && !fits; t++)
        {
            M.ha = ceil(A / M.fl - 0.01) + 2.0;
            M.hc = ceil(C / M.fc - 0.01) + (M.fc > 1.5 ? 1.0 : 0.0);
            M.tile = 2.0 * (M.flip ? float2(M.hc, M.ha) : float2(M.ha, M.hc));
            M.cols = max(floor(res.x / M.tile.x), 1.0);
            fits = M.tile.x <= res.x && ceil(sets / M.cols) * M.tile.y <= res.y - FLARE_ROW0 - haze;
            if (!fits)                                           // smaller, where it shows least
            {
                float2 room = res - float2(0.0, FLARE_ROW0 + haze);
                bool longer = 2.0 * M.ha > (M.flip ? room.y : room.x);
                bool wider = 2.0 * M.hc > (M.flip ? room.x : room.y);
                bool along = 4.0 * (M.fl + 1.0) / fade < (M.fc + 1.0) / (hw + 2.0) && M.fl < FLARE_MAX_FL;
                if (longer || (along && !wider)) M.fl += 1.0;
                else M.fc += 1.0;
            }
        }
        // The tiles are already blurred by a tent fc wide: that much less is left to do
        M.hw = max(sqrt(max(hw * hw - (M.fc * M.fc - 1.0), 0.0)) / M.fc, 1.0);
        return M;
    }
    // Which texel is this pixel of the frame? x = along, y = across; set = -1 if none
    float2 FlareTexel(FlareMap M, float2 uv, out int set)
    {
        float2 px = floor(uv * _ScreenParams.xy) - float2(0.0, FLARE_ROW0);
        float2 t = floor(px / M.tile);
        float n = t.x + t.y * M.cols;
        set = px.y >= 0.0 && t.x < M.cols && n < (float)FlareSets() ? (int)n : -1;
        px -= t * M.tile;
        return M.flip ? px.yx : px;
    }
    // Where texel q (also between texels) of a set is in the frame, in pixels
    float2 FlareTexelPos(FlareMap M, float2 q, int set)
    {
        float2 t;
        t.y = floor((set + 0.5) / M.cols);
        t.x = set - t.y * M.cols;
        return t * M.tile + (M.flip ? q.yx : q) + 0.5 + float2(0.0, FLARE_ROW0);
    }

    // How much of a color is above the threshold (soft knee, brightest channel), relative to white
    float FlareBright(float3 c)
    {
        float thr = FlareThreshold();
        float br = max(c.r, max(c.g, c.b));
        float knee = thr * 0.5;
        float soft = clamp(br - thr + knee, 0.0, 2.0 * knee);
        soft = soft * soft / (4.0 * knee);
        return min(max(soft, br - thr), 64.0 * FlareWhite()) / FlareWhite();
    }

    // The same for one color channel: the light's own color, brightest channel = FlareBright.
    // ch -1 = just the brightness.
    float FlareChan(float3 c, int ch)
    {
        float b = FlareBright(c);
        if (ch >= 0)
        {
            float v = ch == 0 ? c.r : (ch == 1 ? c.g : c.b);
            b *= max(v, 0.0) / max(max(c.r, max(c.g, c.b)), 1e-6);
        }
        return b;
    }

    bool InFrame(float2 g) { return all(g >= 0.0) && all(g <= 1.0); }

    // The bright parts around one texel, for the Lens pass: a tent 2 fl long and fc wide to each
    // side. at: the texel's place on the output, in pixels; g: where its color comes from in the
    // grab; toG: grab offset per pixel; d: the arm's direction.
    float FlareLevel1(FlareMap M, float2 at, float2 g, float2 toG, float2 d, int ch)
    {
        float W1 = 2.0 * M.fl;
        int n = (int)W1, m = (int)M.fc - 1;
        float sum = 0.0, wsum = 0.0;
        float2 res = _ScreenParams.xy;
        float2 e = float2(-d.y, d.x);
        // One tap per pixel, halfway between two pixels, so a tiny light counts the same wherever
        // it is (two pixels per tap made it flicker while moving)
        [branch]
        if (all(at > -(W1 + M.fc)) && all(at < res + W1 + M.fc))
        {
            [loop]
            for (int r = -m; r <= m; r++)
            {
                float wr = 1.0 - abs(r) / M.fc;
                [loop]
                for (int j = -n; j < n; j++)
                {
                    float2 o = d * (j + 0.5) + e * r;
                    float2 sg = g + o * toG;
                    float w = wr * (1.0 - abs(j + 0.5) / W1);
                    [branch] if (InFrame((at + o) / res) && InFrame(sg)) sum += FlareChan(SampleGrab(sg), ch) * w;
                    wsum += w;
                }
            }
        }
        return sum / max(wsum, 1e-5);
    }

    // Stored in alpha as s / 129: always under 0.5 (s is at most 64), so the next passes can tell
    // it's there (a frame without alpha reads 1.0)
    float FlareEncode(float s) { return min(s, 64.0) / 129.0; }
    float FlareRead(float2 px) { return min(tex2Dlod(_GrabTexture, float4(px / _ScreenParams.xy, 0, 0)).a, 0.499) * 129.0; }

    // The falloff from one tap to the next (they're 2 fl apart), and how many to each side
    // until an arm is under 1%
    float FlareStep(FlareMap M) { return exp(-FlareFalloffK() * 2.0 * M.fl / FlareLengthPx()); }
    float FlareReach(FlareMap M)
    {
        float L = FlareLengthPx();
        return min(L, 4.6 * L / FlareFalloffK()) / (2.0 * M.fl);
    }
    // The long streak at texel q, for the Streak pass: averaged, so it stays under 64 too
    float FlareStreak(FlareMap M, float2 q, int set)
    {
        float f = FlareStep(M);
        float reach = FlareReach(M);
        int n = (int)ceil(reach);
        float s = FlareRead(FlareTexelPos(M, q, set));
        float f1 = 1.0, wsum = 1.0;
        [loop]
        for (int k = 1; k <= n; k++)
        {
            f1 *= f;
            float w = f1 * saturate(reach - (k - 1));            // (the last one in part)
            wsum += 2.0 * w;
            float2 a = q + float2(2.0 * k, 0.0), b = q - float2(2.0 * k, 0.0);
            [branch] if (a.x < 2.0 * M.ha) s += w * FlareRead(FlareTexelPos(M, a, set));
            [branch] if (b.x >= 0.0) s += w * FlareRead(FlareTexelPos(M, b, set));
        }
        return s / wsum;
    }
    // Finish pass: a set's streak at pixel p of the frame (d = the arm's direction), blurred
    // across. Two rows of texels per read.
    float FlareTile(FlareMap M, float2 p, float2 d, int set)
    {
        float2 o = p - M.mid;
        float x = (dot(o, d) - 0.5) / M.fl + M.ha;
        float y = (dot(o, float2(-d.y, d.x)) - 0.5) / M.fc + M.hc;
        float last = 2.0 * M.hc - 1.0;
        float sum = 0.0, wsum = 0.0;
        int n = (int)ceil(M.hw + 0.5);
        float r0 = ceil(y - M.hw);
        [loop]
        for (int k = 0; k < n; k++)
        {
            float r = r0 + 2.0 * k;
            float wa = saturate(1.0 - abs(r - y) / M.hw), wb = saturate(1.0 - abs(r + 1.0 - y) / M.hw);
            wsum += wa + wb;
            wa *= (r >= 0.0 && r <= last) ? 1.0 : 0.0;            // off the tile: no light there
            wb *= (r >= -1.0 && r < last) ? 1.0 : 0.0;
            float w = wa + wb;
            [branch] if (w > 0.0) sum += w * FlareRead(FlareTexelPos(M, float2(x, r + wb / w), set));
        }
        return sum / max(wsum, 1e-5);
    }

    float3 FlareColor(float hueShift, float satScale)
    {
        float3 c = lerp(float3(1, 1, 1), HueToRgb(frac(_FlareHue + hueShift)), saturate(_FlareSat * satScale));
        return c / max(dot(c, 1.0 / 3.0), 1e-3);                          // same energy at any hue
    }

    // The flare to add in the Finish pass, in scene light (before color grading)
    float3 FlareLight(float2 uv, float upSign, float2 pixel)
    {
        float2 res = _ScreenParams.xy;
        float L = FlareLengthPx();
        float D = 0.01 * res.x;                       // a light 1% of the frame wide = base gain 1
        bool stored = tex2Dlod(_GrabTexture, float4(0.5, 0.5, 0, 0)).a < 0.75;
        int arms = FlareArms(), sets = FlareSets();
        float kf = FlareFalloffK();
        FlareMap M = FlareLayout();
        // what the Streak pass divided by: 1 + 2 (f + f^2 + ...), the last step in part
        float f = FlareStep(M), reach = FlareReach(M), n1 = ceil(reach) - 1.0;
        float fn = exp(-kf * 2.0 * M.fl / L * n1);
        float whole = (1.0 + 2.0 * (f * (1.0 - fn) / max(1.0 - f, 1e-6) + fn * f * (reach - n1))) * 2.0 * M.fl / D
                    * FlareThicknessGain(FlareThicknessPx());

        float3 streak = float3(0, 0, 0);
        {
            [loop]
            for (int set = 0; set < sets; set++)
            {
                int arm = FlareSetArm(set), ch = FlareSetChan(set);
                float3 chMask = ch < 0 ? float3(1, 1, 1) : float3(ch == 0, ch == 1, ch == 2);
                float2 d = FlareDir(upSign, arm, arms);
                float2 dUV = d / res;
                if (stored) streak += chMask * (FlareTile(M, uv * res, d, set) * whole);
                else
                {
                    // No alpha channel: fewer, jittered taps placed by the falloff (grainier)
                    float noiseA, noiseB;
                    AONoise(pixel, true, noiseA, noiseB);
                    const int N = 24;
                    float span = 1.0 - exp(-kf);
                    float s = 0.0;
                    [loop]
                    for (int k = 0; k < N; k++)
                    {
                        float u = (k + frac(noiseA + arm * 0.618034)) / N;
                        float t = -L / kf * log(1.0 - u * span);
                        float across = (frac(noiseB + k * 0.381966) - 0.5) * FlareThicknessPx();
                        float2 o = dUV * t + float2(-dUV.y, dUV.x) * across;
                        float2 a = uv + o, b = uv - o;
                        s += (InFrame(a) ? FlareChan(SampleGrab(a), ch) : 0.0)
                           + (InFrame(b) ? FlareChan(SampleGrab(b), ch) : 0.0);
                    }
                    streak += chMask * (s * (L / kf * span / N) / D * FlareThicknessGain(FlareThicknessPx()));
                }
            }
        }
        float3 light = streak * (FlareGain() * 1.2) * (FlareNeutral() ? float3(1, 1, 1) : FlareColor(0.0, 1.0));

        return light * FlareWhite();
    }


    // ---------------------------------------------------------------- depth of field
    // Thin-lens depth of field with shaped bokeh, after the Lens pass (so it blurs AO and bloom
    // too, and the flare / color stages come after it). Two passes:
    //   DoF Prefilter: each blurred pixel is averaged over a small disc (about one gap between
    //                  the main pass's samples), only with pixels on its own side of focus and
    //                  at least half as blurred. This fills the gaps between the main pass's
    //                  samples, so small bright lights become solid discs, not dotted patterns.
    //   DoF Gather:    a golden-angle spiral of N samples over this pixel's blur (or a nearer
    //                  pixel's, if a blurred foreground reaches over it). A sample counts if
    //                  this pixel lies inside THAT sample's bokeh shape (scatter-as-gather);
    //                  samples further away than this pixel can't spread wider than twice this
    //                  pixel's own blur, so the background never bleeds over what's in focus.
    // Blur size: the circle of confusion of a lens with the camera's field of view on the
    // chosen sensor: radius = f^2 / (N (s - f)) * |z - s| / z, as a share of the sensor height.
    float _DofOn, _DofFocus01, _DofAF, _DofAFX, _DofAFY, _DofFStop01;
    float _DofAFArea, _DofAFRadius01;
    float _DofTilt01, _DofTiltDir01;
    float _DofExplode, _DofExpStretch01, _DofExpSharp01, _DofExpGlow01;
    float _DofShape, _DofBladeRot01, _DofRoundness, _DofCatEye, _DofSqueeze01, _DofQualityLevel01, _DofQualityExt, _DofView;

    #define DOF_MAX_BLUR 0.25          // largest blur radius, as a share of the frame height
    #define DOF_TAPS_PER_PX 2.0        // most samples per pixel of blur area
    #define DOF_SHARE4 7.0             // blurs bigger than this (radius, pixels) share samples between 4 pixels,
    #define DOF_SHARE16 24.0           // bigger than this between 16 (see DofShare)
    #define DOF_REF_BLUR 0.05          // blurs bigger than this (radius / height) get more samples

    float DofFocusMeters() { return 0.1 * exp2(saturate(_DofFocus01) * log2(1000.0)); }   // 0.1 .. 100 m, log
    // f/0.25 .. f/32, in stops. Below f/1 stands in for bigger sensors: at the same field of
    // view, blur goes with sensor size / f-number, so f/0.25 on full frame = f/1 on 4x5 film.
    float DofFStop()       { return 0.25 * exp2(7.0 * saturate(_DofFStop01)); }
    #define DOF_SENSOR_H 0.024         // full frame sensor height (m); only the ratio to the f-number matters
    int DofShapeIndex() { return (int)round(clamp(_DofShape, 0.0, 11.0)); }   // 0 round, 1..6 = 4..9 blades, 7+ special
    // Quality: 1x .. 64x on a log dial; stops at 16x unless Extended Quality is on. Frames
    // above 4K are held to the work of 16x (Extended: 64x) at 4K, so one huge photo can't
    // stall the graphics card long enough for Windows to reset the driver.
    float DofQ()
    {
        float q = exp2(6.0 * saturate(_DofQualityLevel01));
        float k4 = (3840.0 * 2160.0) / (_ScreenParams.x * _ScreenParams.y);
        float cap = max(1.0, min(16.0, 16.0 * k4));
        if (_DofQualityExt > 0.5) cap = max(cap, min(64.0, 64.0 * k4));
        return clamp(q, 1.0, cap);
    }
    // Most samples one pixel's gather may take: 1024, or 4096 with Extended Quality
    float DofMaxTaps() { return _DofQualityExt > 0.5 ? 4096.0 : 1024.0; }
    // Sample counts grow with the blur radius r (output pixels) past DOF_REF_BLUR, so big bokeh
    // stay solid instead of breaking into dots: up to 4x the samples (2.5x for the prefilter).
    float DofBigFactor(float r) { return clamp(r / (DOF_REF_BLUR * _ScreenParams.y), 1.0, 4.0); }
    int DofTaps(float r)    { return (int)min(DofMaxTaps(), round(64.0 * pow(DofQ(), 0.7) * DofBigFactor(r))); }
    int DofPreTaps(float r) { return (int)round(16.0 * pow(DofQ(), 0.3) * min(DofBigFactor(r), 2.5)); }

    // Screen Space Reflections (the passes and helpers are further down)
    bool SSRActive()
    {
        bool doFx = FxOn();
        return _SSROn > 0.5 && doFx && DepthUsable() && !SideBlocks();
    }
    // Show Reflections Only (camera preview, never a photo): the reflection passes draw just what
    // they'd mix into the picture, on black. Auto exposure holds its last reading meanwhile (the
    // meter would see a black frame), Lens only applies its geometry, and AO, bloom, depth of
    // field, flare, color and vignette are skipped.
    bool SSRViewOn()
    {
        return _SSRView > 0.5 && _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5 && SSRActive();
    }

    bool DofActive()
    {
        bool doFx = FxOn();
        bool preview = _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;
        bool aoView = _AOOn > 0.5 && _AOView > 0.5 && preview;
        return _DofOn > 0.5 && doFx && !aoView && !SSRViewOn() && DepthUsable();
    }

    // Where this output pixel's color came from in the Lens pass (same math as fragLens), and
    // how many source pixels one output pixel spans there (the distortion's local zoom)
    float2 LensSourceUV(float2 uv, float upSign, out float scale)
    {
        float aspect = _ScreenParams.x / _ScreenParams.y;
        float2 halfExt;
        GetFrame(aspect, halfExt);
        float2 lensExt = (_FitLensToFrame > 0.5) ? halfExt : float2(0.5, 0.5);
        float2 c = uv - 0.5;
        float2 p = float2(c.x * aspect, c.y);
        float2 corner = float2(lensExt.x * aspect, lensExt.y);
        float r2 = dot(p, p) / dot(corner, corner);
        float theta = BarrelTheta();
        float k = DistortK(r2, theta) + _DistortionCubic * r2 * r2;
        float kCorner = DistortK(1.0, theta) + _DistortionCubic;
        float fit = (_AutoFit > 0.5) ? 1.0 / max(kCorner, 1.0) : 1.0;
        scale = max(k * fit / _Zoom, 1e-3);
        float2 g = 0.5 + c * k * fit / _Zoom;
        if (ShiftActive())
        {
            // the shift's own local zoom, from a one-pixel step
            float kk = ShiftScale(upSign);
            float2 q = ShiftMap(g, upSign, kk);
            float2 q1 = ShiftMap(g + float2(0.0, scale / _ScreenParams.y), upSign, kk);
            scale = max(length((q1 - q) * _ScreenParams.xy), 1e-3);
            g = q;
        }
        return g;
    }

    float DofDepth(float2 g, float depthFlip)
    {
        float z = SceneEyeDepth(g, depthFlip);
        return z > _ProjectionParams.z * 0.98 ? 1e6 : z;         // sky / far plane: infinity
    }

    // Per-pixel setup shared by both passes
    struct DofLens
    {
        float s;          // focus distance (m)
        float K;          // blur radius in output pixels = K * (z - s) / z
        float cap;        // largest radius, output pixels
        float scale;      // source pixels per output pixel
        float2 src;       // this pixel in source (depth) UV
        // Focus tilt: the plane of sharp focus turned around the focus point
        bool tilt;
        float3 n;         // the plane's normal (view space, y up, z forward)
        float nF;         // dot(n, focus point)
        float2 rd;        // this pixel's view ray (x, y at depth 1)
        float2 rdo;       // ray change per output pixel of offset
        float Kn;         // K * (s - f): the blur scale without the focus distance
        float f;          // focal length (m)
        float back;       // the backdrop starts here (m)
    };

    // Area Autofocus: 1% .. 50% of the frame height around the AF point, log
    float DofAFRadius() { return 0.01 * exp2(saturate(_DofAFRadius01) * 5.6438562); }
    // Area Autofocus: what fills the circle around the AF point (g = its centre in the source
    // picture, reach = the radius there in UV). A plain average of near and far things would
    // land between them, on nothing, so the looks are first sorted by distance (a histogram,
    // bins 7% apart) and only the group that fills the most of the circle is averaged. Whatever
    // is clearly nearer or farther than that group doesn't count at all. If a separate, nearer
    // group fills about half as much or more, it wins instead (a face in front of a wall that
    // fills more of the circle). The middle of the circle counts twice as much as its rim.
    #define AFA_N 96
    #define AFA_BINS 148
    #define AFA_LO -4.3219281          // log2 of 0.05 m; the sky counts as 1000 m, bin 142
    float DofAreaFocus(float2 g, float2 reach, float depthFlip)
    {
        float hist[AFA_BINS];
        [loop] for (int b0 = 0; b0 < AFA_BINS; b0++) hist[b0] = 0.0;
        [loop]
        for (int i = 0; i < AFA_N; i++)
        {
            float f = (i + 0.5) / AFA_N;
            float a = i * 2.39996323;
            float2 q = g + float2(cos(a), sin(a)) * sqrt(f) * reach;
            float z = log2(clamp(DofDepth(q, depthFlip), 0.05, 1000.0));
            float w = all(q == saturate(q)) ? 1.0 - 0.5 * f : 0.0;    // outside the picture: nothing there
            float x = max(z - (AFA_LO), 0.0) * 10.0;
            int b = (int)x;
            float t = x - b;                                         // shared by two bins, so it moves smoothly
            hist[b] += w * (1.0 - t);
            hist[b + 1] += w * t;
        }
        // How much of the circle is within about 15% of each bin's distance; the fullest wins
        float dens[AFA_BINS];
        float top = 0.0;
        int pick = 0;
        dens[0] = 0.0;
        dens[AFA_BINS - 1] = 0.0;
        [loop]
        for (int k = 1; k < AFA_BINS - 1; k++)
        {
            float s = hist[k] + (hist[k - 1] + hist[k + 1]) * 0.5;
            dens[k] = s;
            if (s > top) { top = s; pick = k; }
        }
        // A separate group in front of it: with a gap in between, so a floor or a wall seen at an
        // angle stays one group. (0.4: a rounded thing spreads over more bins than a flat wall.)
        float gap = top;
        float nearTop = 0.4 * top;
        int nearPick = pick;
        [loop]
        for (int m = pick - 1; m >= 1; m--)
        {
            gap = min(gap, dens[m]);
            if (dens[m] > nearTop && gap < 0.6 * dens[m]) { nearTop = dens[m]; nearPick = m; }
        }
        // The average distance of that group: from its fullest bin outward both ways, for as long
        // as the bins stay well filled (fading out from 75% to 45% as full, so nothing jumps; the
        // bins right next to it always count, since every distance is shared by two)
        float sum = hist[nearPick] * nearPick, ws = hist[nearPick];
        float2 u = 1.0;
        [loop]
        for (int j = 1; j < AFA_BINS && max(u.x, u.y) > 0.0; j++)
        {
            int lo = max(nearPick - j, 0), hi = min(nearPick + j, AFA_BINS - 1);     // (both end bins are empty)
            if (j > 1) u = min(u, saturate((float2(dens[lo], dens[hi]) / max(dens[nearPick], 1e-5) - 0.45) * 3.3333));
            sum += hist[lo] * u.x * lo + hist[hi] * u.y * hi;
            ws += hist[lo] * u.x + hist[hi] * u.y;
        }
        float c = AFA_LO + 0.1 * sum / max(ws, 1e-5);
        return exp2(c);
    }

    // Autofocus: the nearest of 5 depth samples in a small cross at the AF point, so a thin
    // strand of hair under the point still gets focus; with Area Autofocus on, what fills the
    // circle around it. AF X / Y: 0..1 across / down the image. Only for the vertex shader
    // (vertFocus and the depth of field's), once per frame; pixels read AFDistance.
    float DofAutoFocus(float upSign, float depthFlip)
    {
        float2 af = float2(saturate(_DofAFX), saturate(_DofAFY));
        af.y = upSign > 0.0 ? 1.0 - af.y : af.y;                  // image rows count down
        float sc;
        float2 g = LensSourceUV(af, upSign, sc);
        float2 px = _ScreenParams.y / _ScreenParams.xy;           // one frame height, in UV
        float z;
        [branch]
        if (_DofAFArea > 0.5) z = DofAreaFocus(g, px * DofAFRadius() * sc, depthFlip);
        else
        {
            px *= 0.003;                                          // 0.3% of the frame height
            z = DofDepth(g, depthFlip);
            z = min(z, DofDepth(g + float2(px.x, 0), depthFlip));
            z = min(z, DofDepth(g - float2(px.x, 0), depthFlip));
            z = min(z, DofDepth(g + float2(0, px.y), depthFlip));
            z = min(z, DofDepth(g - float2(0, px.y), depthFlip));
        }
        return min(z, 1e4);
    }

    // What autofocus found, from the pass's vertex shader (v2fDof.zFocus): x if the grab's v
    // goes up the picture, y if down. Each pass that needs it sets this first.
    static float2 gAFDist = float2(1.5, 1.5);
    float AFDistance(float upSign) { return upSign > 0.0 ? gAFDist.x : gAFDist.y; }
    // The focus distance (m)
    float DofFocusDistance(float upSign) { return _DofAF > 0.5 ? AFDistance(upSign) : DofFocusMeters(); }

    // View ray (x, y at depth 1, y up) through a source UV
    float2 DofRay(float2 g, float upSign)
    {
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        return float2(g.x - 0.5, (g.y - 0.5) * upSign) * 2.0 / proj;
    }

    DofLens DofSetup(float2 uv, float upSign)
    {
        DofLens L;
        L.src = LensSourceUV(uv, upSign, L.scale);
        float projY = abs(UNITY_MATRIX_P._m11);                   // 1 / tan(vertical FOV / 2)
        float S = DOF_SENSOR_H;
        float f = 0.5 * S * projY;                                 // focal length for this FOV and sensor
        L.f = f;
        L.s = max(DofFocusDistance(upSign), 1.05 * f);
        float H = _ScreenParams.y;
        L.Kn = f * f / DofFStop() / S * 0.5 * H / L.scale;
        L.K = L.Kn / (L.s - f);
        L.cap = DOF_MAX_BLUR * H;

        // Focus tilt: the sharp plane leans by up to 88 degrees toward Tilt Direction (that side
        // gets farther), turning around the focus point: the AF point with Autofocus on, else
        // the centre at Focus Distance. Each sample then gets its own focus distance: where its
        // view ray meets the plane.
        float th = (_TiltShift > 0.5 ? saturate(_DofTilt01) : 0.0) * 1.5358897;   // 88 degrees; 0 while Tilt-Shift is off
        L.tilt = th > 1e-3;
        float ph = saturate(_DofTiltDir01) * 6.2831853;
        float2 dir = float2(sin(ph), cos(ph));                    // 0 = up, 0.25 = right
        L.n = float3(-dir * sin(th), cos(th));
        float2 fr = 0;
        [branch] if (L.tilt && _DofAF > 0.5)                      // straight on, only its depth counts
        {
            float2 af = float2(saturate(_DofAFX), saturate(_DofAFY));
            af.y = upSign > 0.0 ? 1.0 - af.y : af.y;
            float sc;
            fr = DofRay(LensSourceUV(af, upSign, sc), upSign);
        }
        gMaskFocus = DofFocusDistance(upSign);
        L.back = BackdropActive() ? PopDistanceMeters() : 1e9;
        L.nF = dot(L.n, float3(fr, 1.0) * L.s);
        L.rd = DofRay(L.src, upSign);
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), projY);
        L.rdo = float2(1.0, upSign) * L.scale / _ScreenParams.xy * 2.0 / proj;
        return L;
    }

    // Signed blur radius in output pixels for depth z at offset o (output pixels) from this
    // pixel: + behind focus, - in front
    float DofCoC(DofLens L, float z, float2 o)
    {
        float s = L.s;
        float K = L.K;
        if (L.tilt)
        {
            float den = dot(L.n, float3(L.rd + o * L.rdo, 1.0));
            s = den > 1e-5 ? L.nF / den : -1.0;
            s = s > 0.0 ? clamp(s, 1.05 * L.f, 1e4) : 1e4;        // ray never meets the plane: infinity
            K = L.Kn / (s - L.f);
        }
        float r = clamp(K * (z - s) / z, -L.cap, L.cap);
        // The backdrop: sharp, or blurred evenly like something very far away
        if (z > L.back) r = _BackdropBlur > 0.5 ? min(L.K, L.cap) : 0.0;
        return r;
    }

    // Both depth of field passes' vertex shader. Nothing is drawn while Depth of Field is off. zNear = the
    // nearest depth in the frame (96 x 54 looks, once per corner of the quad instead of once per
    // pixel): the Gather pass skips the part of its foreground search that could only find
    // something nearer than that. The whole frame counts, so its orientation doesn't matter.
    // zFocus = what autofocus found, also once per corner. Which way up the grab is can only be
    // told per pixel, so it's worked out for both: x if its v goes up the picture, y if down.
    struct v2fDof
    {
        float4 pos : SV_POSITION;
        float4 grabPos : TEXCOORD0;
        float4 screenPos : TEXCOORD1;
        nointerpolation float zNear : TEXCOORD2;
        nointerpolation float2 zFocus : TEXCOORD3;
        UNITY_VERTEX_OUTPUT_STEREO
    };
    float DofNearest()
    {
        float z = 1e6;
        [loop]
        for (int y = 0; y < 54; y++)
        {
            [unroll]
            for (int x = 0; x < 96; x++)
                z = min(z, SceneEyeDepth(float2((x + 0.5) / 96.0, (y + 0.5) / 54.0), 1.0));
        }
        return max(z, 0.01);
    }
    // Both ways up (one call site, so autofocus is only compiled once)
    float2 AFBothWays()
    {
        float2 z = 0.0;
        [loop]
        for (int k = 0; k < 2; k++)
        {
            float up = k == 0 ? 1.0 : -1.0;
            float s = DofAutoFocus(up, up);
            z = k == 0 ? s.xx : float2(z.x, s);
        }
        return z;
    }
    v2fDof DofVert(appdata v, bool search)
    {
        v2f b = vert(v);
        v2fDof o;
        UNITY_INITIALIZE_OUTPUT(v2fDof, o);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
        bool on = _Enabled > 0.5 && _VRChatMirrorMode < 0.5 && _VRChatCameraMode > 0.5 && DofActive();
        o.pos = on ? b.pos : float4(0, 0, 0, 0);
        o.grabPos = b.grabPos;
        o.screenPos = b.screenPos;
        o.zNear = 0.0;
        [branch] if (on && search) o.zNear = DofNearest();
        [branch] if (on && _DofAF > 0.5) o.zFocus = AFBothWays();
        return o;
    }
    // The other passes that use the autofocus distance (exposure meter, Lens, readout watermark):
    // drawn like any other pass
    v2fDof vertFocus(appdata v)
    {
        v2f b = vertAny(v);
        v2fDof o;
        UNITY_INITIALIZE_OUTPUT(v2fDof, o);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
        o.pos = b.pos;
        o.grabPos = b.grabPos;
        o.screenPos = b.screenPos;
        bool on = _Enabled > 0.5 && _VRChatMirrorMode < 0.5 && _VRChatCameraMode > 0.5 && DepthUsable();
        [branch] if (on && (_DofAF > 0.5 || _AEOn > 0.5)) o.zFocus = AFBothWays();
        return o;
    }
    v2fDof vertDofPre(appdata v)    { return DofVert(v, false); }
    v2fDof vertDofGather(appdata v) { return DofVert(v, true); }
    // Largest foreground blur (output pixels) anything in the frame can have at this pixel's
    // scale. A little nearer than the nearest look found, to be safe. No limit with a tilted
    // focus plane (the focus distance changes across the frame).
    float DofMaxFront(DofLens L, float zNear)
    {
        float z = zNear * 0.9;
        return L.tilt ? L.cap : clamp(L.K * (L.s - z) / z, 0.0, L.cap);
    }

    // ---- Highlight Recovery (was "City Lights"): for night skylines behind a popped-out subject, so the lights turn into
    // separate, solid bokeh balls instead of a wash. Runs in the Lens pass on the background
    // only (Pop-Out mask), before Depth of Field builds the bokeh from the result.
    //   Keep Highlights: Background Exposure leaves lights alone. A light = brighter than T
    //     (T = the camera's white x 2^(-6 x dial)), with a soft ramp from T/2.
    //   Light Spacing: a light is kept only if it's the brightest within about 1.6 bokeh widths
    //     at 100% (radius = dial x 3.2 x its own blur radius, from Depth of Field; 1% of the
    //     frame height without it), looked up in the City Max map. Weaker ones (under 80% of
    //     it) fade to the darkened background, glow and all.
    //   Light Boost: multiplies the kept lights, x1 -> x32.
    // Local maxima for Light Spacing: the City Max pass stores, for every pixel, the brightest
    // pixel of the 8 x 8 around it (before auto exposure), as log2 of it against the camera's
    // white, -8..+4 EV in 0..1 of alpha. The Lens pass looks at that map across the spacing
    // disc: a few dozen taps then cover the disc (sparse taps on the picture itself miss most
    // small lights).
    float CityMaxEncode(float L)
    {
        return saturate((log2(max(L, 1e-8)) + _CamExposure + 8.0) / 12.0);
    }
    float CityMaxDecode(float a)
    {
        return exp2(a * 12.0 - 8.0 - _CamExposure);
    }
    // A quantized level compares with itself exactly whatever the alpha channel's precision
    float CityMaxQuant(float L)
    {
        return CityMaxDecode(round(CityMaxEncode(L) * 255.0) / 255.0);
    }
    float CityLightGain(float3 col, float2 uv, float2 g, float upSign, float depthFlip, float m, float bg)
    {
        const float3 lw = float3(0.2126, 0.7152, 0.0722);
        float W = exp2(-_CamExposure);
        float L = dot(col, lw);
        float T = W * exp2(-6.0 * saturate(_BgKeepHi));
        float keep = smoothstep(0.5 * T, T, L);
        float p = keep;
        if (keep > 0.0 && _BgSpacing > 0.001)
        {
            float R = 0.01 * _ScreenParams.y;                                 // without Depth of Field
            if (DofActive())
            {
                DofLens Ld = DofSetup(uv, upSign);
                R = abs(DofCoC(Ld, DofDepth(Ld.src, depthFlip), float2(0.0, 0.0)));
            }
            float Rx = min(saturate(_BgSpacing) * 3.2 * max(R, 2.0), 0.3 * _ScreenParams.y);
            float on = saturate((Rx - 4.0) / 4.0);                            // fades in from 4 px
            if (on > 0.0)
            {
                // compared before auto exposure, like the map; the map's 8 x 8 maxima overlap,
                // so taps about 6.5 px apart cover the disc (at most 64). This pixel counts as
                // its light's peak (the map here), so a light's glow goes with its centre.
                float2 g0 = (floor(saturate(g) * _ScreenParams.xy) + 0.5) / _ScreenParams.xy;
                float Lq = max(CityMaxQuant(L / max(gAEGain, 1e-6)),
                               CityMaxDecode(round(PicFrom(1, g0).a * 255.0) / 255.0));
                float mx = Lq;
                int n = (int)clamp(ceil(1.5 * 3.14159265 * Rx * Rx / 64.0), 8.0, 64.0);
                [loop]
                for (int t = 0; t < n; t++)
                {
                    float f = (t + 0.5) / n;
                    float r = Rx * sqrt(f);
                    float a = t * 2.39996323;
                    float2 off = float2(cos(a), sin(a)) * r / _ScreenParams.xy;
                    float2 gt = (floor(saturate(g + off) * _ScreenParams.xy) + 0.5) / _ScreenParams.xy;   // texel centre
                    float tq = round(PicFrom(1, gt).a * 255.0) / 255.0;
                    mx = max(mx, CityMaxDecode(tq));
                }
                // the brightest light of the disc compares equal and stays; within 3% both
                // stay; under 80% of it, faded
                p *= lerp(1.0, smoothstep(0.8, 0.97, Lq / max(mx, 1e-8)), on);
            }
        }
        p *= m;
        float boost = exp2(5.0 * saturate(_BgBoost01));
        return lerp(bg, 1.0, p) + (boost - 1.0) * p;
    }

    // Signed-distance helpers for the special bokeh shapes (units of the bokeh radius, < 0 inside)
    float DofSdEllipse(float2 p, float2 c, float2 r, float ang)
    {
        p -= c;
        float cs = cos(ang), sn = sin(ang);
        p = float2(cs * p.x + sn * p.y, -sn * p.x + cs * p.y);
        return (length(p / r) - 1.0) * min(r.x, r.y);
    }
    float DofSmin(float a, float b, float k)
    {
        float h = saturate(0.5 + 0.5 * (b - a) / k);
        return lerp(b, a, h) - k * h * (1.0 - h);
    }
    float DofSdHeart(float2 p)                    // tip at the origin, about 1.1 tall
    {
        p.x = abs(p.x);
        if (p.y + p.x > 1.0) return length(p - float2(0.25, 0.75)) - 0.35355339;
        float2 a = p - float2(0.0, 1.0);
        float2 b = p - 0.5 * max(p.x + p.y, 0.0);
        return sqrt(min(dot(a, a), dot(b, b))) * sign(p.x - p.y);
    }
    float DofSdStar5(float2 p, float r, float rf)  // five points, one straight up
    {
        const float2 k1 = float2(0.809016994375, -0.587785252292);
        const float2 k2 = float2(-k1.x, k1.y);
        p.x = abs(p.x);
        p -= 2.0 * max(dot(k1, p), 0.0) * k1;
        p -= 2.0 * max(dot(k2, p), 0.0) * k2;
        p.x = abs(p.x);
        p.y -= r;
        float2 ba = rf * float2(-k1.y, k1.x) - float2(0.0, 1.0);
        float h = clamp(dot(p, ba) / dot(ba, ba), 0.0, r);
        return length(p - ba * h) * sign(p.y * ba.x - p.x * ba.y);
    }
    float DofSdTriangle(float2 p, float2 p0, float2 p1, float2 p2)
    {
        float2 e0 = p1 - p0, e1 = p2 - p1, e2 = p0 - p2;
        float2 v0 = p - p0, v1 = p - p1, v2 = p - p2;
        float2 pq0 = v0 - e0 * saturate(dot(v0, e0) / dot(e0, e0));
        float2 pq1 = v1 - e1 * saturate(dot(v1, e1) / dot(e1, e1));
        float2 pq2 = v2 - e2 * saturate(dot(v2, e2) / dot(e2, e2));
        float sg = sign(e0.x * e2.y - e0.y * e2.x);
        float dd = min(min(dot(pq0, pq0), dot(pq1, pq1)), dot(pq2, pq2));
        float ss = min(min(sg * (v0.x * e0.y - v0.y * e0.x), sg * (v1.x * e1.y - v1.y * e1.x)),
                       sg * (v2.x * e2.y - v2.y * e2.x));
        return -sqrt(dd) * sign(ss);
    }
    float DofSdPaw(float2 p)                      // rounded-triangle pad below, four toes above
    {
        p /= 0.86;
        float tri = DofSdTriangle(p, float2(0.0, -0.13), float2(-0.47, -0.70), float2(0.47, -0.70)) - 0.25;
        float pad = DofSmin(tri, DofSdEllipse(p, float2(0.0, -0.58), float2(0.60, 0.36), 0.0), 0.12);
        float2 m = float2(abs(p.x), p.y);
        float toes = min(DofSdEllipse(m, float2(0.36, 0.58), float2(0.25, 0.38), -0.12),
                         DofSdEllipse(m, float2(0.80, 0.00), float2(0.24, 0.38), 0.40));
        return min(pad, toes) * 0.86;
    }
    float DofSdFish(float2 p)                     // facing left, forked tail on the right
    {
        float body  = DofSdEllipse(p, float2(-0.20, 0.0), float2(0.60, 0.40), 0.0);
        float stem  = DofSdEllipse(p, float2(0.40, 0.0), float2(0.24, 0.11), 0.0);
        float top   = DofSdEllipse(p, float2(-0.06, 0.37), float2(0.28, 0.13), -0.40);
        float belly = DofSdEllipse(p, float2(-0.14, -0.42), float2(0.15, 0.08), -0.80);
        float tail  = min(DofSdEllipse(p, float2(0.64, 0.20), float2(0.25, 0.115), 1.0),
                          DofSdEllipse(p, float2(0.64, -0.20), float2(0.25, 0.115), -1.0));
        float d = DofSmin(body, stem, 0.10);
        d = DofSmin(d, top, 0.06);
        d = DofSmin(d, belly, 0.05);
        return DofSmin(d, tail, 0.05);
    }

    // How far a point q (in units of a bokeh's radius, y up) is from the bokeh's center
    // relative to its edge: < 1 inside. Every shape fits inside the unit circle.
    // Blades make a polygon (Roundness bends its sides back toward a circle); the special
    // shapes are signed distance fields, so 1 + distance. Oval squeezes it horizontally, Cat's
    // Eye cuts it with a second circle pushed out toward the frame edge (optical vignetting).
    // flip = -1 for a bokeh in front of the focus: like a real lens, it shows the aperture
    // upside down (a heart behind the focus is upright, one in front points up).
    // Explosive bokeh (floral bloom lenses): bokeh stretch along the line from the frame
    // centre, more toward the edges (1x in the middle, up to 1 + 5 x Stretch in the corners),
    // thin out by the square root of that, taper to a sharp tip at the outer end and glow
    // brighter toward the tip. Round in the middle of the frame. Bokeh in front of the focus
    // point inward (the aperture image is flipped there).
    float DofExpStretch(float rn)
    {
        return _DofExplode > 0.5 ? 1.0 + 5.0 * saturate(_DofExpStretch01) * pow(saturate(rn), 1.5) : 1.0;
    }
    // How wide explosive bokeh get across the radius, in blur radii (the gather samples an
    // ellipse this wide and DofExpStretch long, so thin petals still get plenty of samples)
    float DofExpWidth(float rn)
    {
        if (_DofExplode < 0.5) return 1.0;
        float amt = saturate(2.0 * rn);
        return (1.0 + 0.6 * saturate(_DofExpSharp01) * amt) / sqrt(DofExpStretch(rn));
    }
    // How far a frame position p (y up, in frame heights from the centre) is from the
    // centre, 0 .. 1 at the corners
    float DofFrameRadius(float2 p)
    {
        return length(p) / length(float2(0.5 * _ScreenParams.x / _ScreenParams.y, 0.5));
    }
    // The ellipse a pixel gathers bokeh of blur radius r from: sE blur radii along the line
    // from the frame centre, sW across, n samples. Explosive bokeh reach further toward the
    // edges, so the reach is the stretch a little further out (rn + how far it reaches), so a
    // petal from a light further out isn't cut short. Samples grow with the ellipse's area
    // compared with a disc, so the sampling stays as dense as for round bokeh.
    // Explosive bokeh's per-frame constants, worked out once per pixel instead of per sample
    struct DofExpK { float invHd; float kS; float sharp; float pw; float wk; float gexp; float tA; };
    DofExpK DofExpConsts()
    {
        DofExpK K;
        K.invHd = 1.0 / length(float2(0.5 * _ScreenParams.x / _ScreenParams.y, 0.5));
        K.kS = 5.0 * saturate(_DofExpStretch01);                 // stretch = 1 + kS rn^1.5
        K.sharp = saturate(_DofExpSharp01);
        K.pw = 1.8 * K.sharp;                                     // taper exponent
        K.wk = 1.0 + 0.6 * K.sharp;                               // taper's widest point
        K.gexp = 2.0 * clamp(_DofExpGlow01, 0.0, 2.0);           // tip glow strength (1 at the default)
        K.tA = 1.0 / (1.0 + 0.842 * pow(max(K.sharp, 1e-6), 0.893)); // taper area / oval area (fitted)
        return K;
    }
    // Where a pixel gathers bokeh of blur radius r from: the petal-shaped region holding every
    // sample whose bokeh could reach it (a disc for round bokeh), sE blur radii along the line
    // from the frame centre and sB across (times the taper, which covers tA of the oval). The
    // reach uses the stretch a little further out (rn + how far it reaches), so a petal from a
    // light further out isn't cut short. Samples grow with the region's area, so it's sampled
    // as densely as round bokeh, and no sample is spent where no bokeh can come from.
    // sW = the widest the region gets (for the prefilter). nh = half the samples before the cap
    // by blur area (the foreground step takes that many, at most n).
    struct DofSpread { float sE; float sW; float sB; float tA; float amt; int n; int nh; };
    DofSpread DofSpreadFor(float r, float rn)
    {
        DofSpread S;
        S.sE = 1.0;
        S.sW = 1.0;
        S.sB = 1.0;
        S.tA = 1.0;
        S.amt = 0.0;
        if (_DofExplode > 0.5)
        {
            float hd = length(float2(0.5 * _ScreenParams.x / _ScreenParams.y, 0.5));
            float rnE = saturate(rn + r * DofExpStretch(rn) / (_ScreenParams.y * hd));
            S.sE = DofExpStretch(rnE);
            S.sW = max(DofExpWidth(rn), DofExpWidth(rnE));
            S.sB = 1.0 / sqrt(DofExpStretch(rn));
            S.amt = saturate(2.0 * rn);
            S.tA = lerp(1.0, 1.0 / (1.0 + 0.842 * pow(max(saturate(_DofExpSharp01), 1e-6), 0.893)), S.amt);
        }
        S.n = (int)min(DofMaxTaps(), round(DofTaps(r) * max(S.sE * S.sB * S.tA, 1.0)));
        S.nh = S.n >> 1;
        // A small blur only holds so many pixels: many more samples than that add nothing you
        // could see. 2 per pixel of it, plus a few for tiny blurs as Quality goes up
        float px = 3.14159265 * r * r * S.sE * S.sB * S.tA;
        S.n = min(S.n, max(12, (int)ceil(DOF_TAPS_PER_PX * px + 16.0 * min(pow(DofQ(), 0.354) - 1.0, 1.67))));
        return S;
    }
    // Big blurs share their samples: each pixel of a 4 x 4 (or 2 x 2) block takes a different
    // 1/16 (1/4) of them and the Smooth pass averages the block, so together they still hold all
    // of them. A blur this wide has no detail that small, so it looks the same for a fraction of
    // the reads. Returns how many pixels share: 1, 4 or 16. r = blur radius, n = its samples.
    int DofShare(float r, int n)
    {
        return r > DOF_SHARE16 && n >= 256 ? 16 : (r > DOF_SHARE4 && n >= 64 ? 4 : 1);
    }
    // Which share this pixel takes (0 .. share - 1), from its place in the block
    int DofShareAt(float2 uv, int share)
    {
        int2 q = (int2)floor(uv * _ScreenParams.xy);
        return share == 16 ? (q.x & 3) + 4 * (q.y & 3) : (share == 4 ? (q.x & 1) + 2 * (q.y & 1) : 0);
    }
    // Sample t of n over that region: a golden-angle spiral over a unit disc, squeezed across
    // into the petal's taper (so samples bunch up toward the thin tip, where detail is).
    // f = +1 for bokeh behind the focus (tips point out), -1 in front (tips point in). Returns
    // the offset in output pixels; jac = the share of the area the sample stands for (1 on
    // average), which weights everything it adds. mine / share: this pixel takes every
    // share-th sample of a spiral of n * share, starting at mine (0 / 1 = all of it).
    float2 DofPetalTap(int t, int n, int mine, int share, float r, DofSpread S, DofExpK K, float2 eo, float2 no, float f,
                       out float jac)
    {
        int k = t * share + mine;
        float rr = sqrt((k + 0.5) / (n * share));
        float a = k * 2.39996323;
        float x = cos(a) * rr, y = sin(a) * rr;
        float wS = 1.0;
        [branch] if (S.amt > 0.0)
            wS = lerp(1.0, K.wk * pow(max(0.5 - 0.5 * x, 1e-4), K.pw), S.amt);
        jac = wS / S.tA;
        return -f * (eo * (x * S.sE) + no * (y * wS * S.sB)) * r;
    }
    // q: from the sample to this pixel in units of the sample's blur radius (y up, already
    // flipped for the foreground); ex = (the SAMPLE's direction from the frame centre, its
    // rn). Returns q in the unit shape's space, the brightness gain there, how much the warp
    // squeezes distances at that spot (to keep edges about one pixel soft) and the petal's
    // area compared with the round bokeh's (for how much of a pixel it covers).
    float2 DofExplodeWarp(float2 q, float3 ex, DofExpK K, out float gain, out float grad, out float area)
    {
        float2 e = ex.xy;
        float2 nrm = float2(e.y, -e.x);
        float rn = saturate(ex.z);
        float sx = 1.0 + K.kS * rn * sqrt(rn);
        float rs = sqrt(sx);
        float x = dot(q, e) / sx;                                 // -1 inner end .. +1 tip
        float y = dot(q, nrm) * rs;
        float u = saturate(0.5 * (1.0 - x));                      // 1 inner end, 0 tip
        float amt = saturate(2.0 * rn);                           // fades in from the middle
        float w = max(lerp(1.0, K.wk * pow(max(u, 1e-4), K.pw), amt), 1e-3);
        y /= w;
        float ge = K.gexp * amt;
        gain = ge > 0.0 ? pow(0.25 + 1.6 * pow(max(1.0 - u, 1e-4), 1.6), ge) : 1.0;
        grad = length(float2(x / sx, y * rs / w)) / (length(float2(x, y)) + 1e-6);
        area = rs * lerp(1.0, K.tA, amt);                         // the taper's area vs the disc's
        return x * e + y * nrm;
    }

    // pt = the sample's frame position (y up, frame heights from the centre): cat's eye and
    // explosive bokeh follow where the light is in the frame. Returns the distance (< 1
    // inside); gain = brightness at that spot, area = the bokeh's area / a round one's.
    float DofShapeDist(float2 q, float2 pt, float flip, DofExpK K, out float gain, out float area)
    {
        float pl = length(pt) + 1e-6;
        float rn = pl * K.invHd;
        float2 en = pt / pl;
        float2 catV = -en * clamp(_DofCatEye, 0.0, 1.6) * rn;
        q.x *= 1.0 + saturate(_DofSqueeze01);                     // Oval: 1x .. 2x taller than wide
        float2 qa = q * flip;
        gain = 1.0;
        area = 1.0;
        float grad = 1.0;
        if (_DofExplode > 0.5) qa = DofExplodeWarp(qa, float3(en, rn), K, gain, grad, area);
        float r = length(qa) + 1e-6;
        float d = r;
        int idx = DofShapeIndex();
        if (idx >= 1 && idx <= 6)
        {
            int n = idx + 3;                                      // 4 .. 9 blades
            float seg = 6.2831853 / n;
            float rot = saturate(_DofBladeRot01) + (n == 4 ? 0.5 : 0.0);   // 4 blades: a square at 0%
            float a = atan2(qa.y, qa.x) - rot * seg + 1.5707963;
            a = a - seg * floor(a / seg) - 0.5 * seg;
            float poly = cos(3.14159265 / n) / cos(a);
            d = r / lerp(poly, 1.0, saturate(_DofRoundness));
        }
        else if (idx >= 7)
        {
            float ang = saturate(_DofBladeRot01) * 6.2831853;     // a full turn
            float cs = cos(ang), sn = sin(ang);
            float2 p = float2(cs * qa.x + sn * qa.y, -sn * qa.x + cs * qa.y);
            float sd;
            if (idx == 7)       sd = DofSdHeart(p * 0.632 + float2(0.0, 0.63)) / 0.632;
            else if (idx == 8)  sd = DofSdStar5(p, 1.0, 0.42);
            else if (idx == 9)  sd = max(r - 1.0, 0.5 - r);        // mirror (reflex) lens ring
            else if (idx == 10) sd = DofSdPaw(p);
            else                sd = DofSdFish(p);
            d = 1.0 + sd;
        }
        d = max(d, length(qa * flip - catV));
        return 1.0 + (d - 1.0) / max(grad, 1e-3);                 // grad = 1 unless explosive
    }
    // ---------------------------------------------------------------- auto exposure
    // The meter pass reads the untouched picture (16 x 16 samples, 32 x 32 for Focus Highlights, over the visible frame, with
    // depth) and works out how many EV to add; it stores that in the alpha of 10 pixels (bytes
    // 90, high, low, ...) and the Lens pass reads it back after the next grab. With Smoothing
    // above 0 it eases from the last frame's reading (so a photo matches the preview).
    //   Scene: a histogram of log brightness; the mean of the 40%..95% part (ignores dark
    //   corners and the few brightest spots) is set to middle grey (18%).
    //   Subject: the mean log brightness of what's near the focus distance (Autofocus's
    //   distance with it on, else Focus Distance); sky never counts. Falls back to Scene
    //   while less than about 3% of the frame is near the focus.
    //   Focus Highlights: only what's on the plane of focus counts (within the depth of field
    //   with Depth of Field on, else about +-10% of the focus distance; sharp cut-off, so a
    //   bright background never counts), and its brightest part is set just below white.
    //   Highlight Limit is the share of that in-focus part allowed to clip (0.5% = its
    //   brightest spot, at most 50%). 32 x 32 samples. Falls back to Scene while almost nothing is in focus.
    //   Highlight Limit (below 100%): no brighter than lets that share of the frame clip.
    #define AE_GRID 16
    #define AE_BINS 64
    #define AE_LO (-14.0)
    #define AE_HI 6.0

    int AEMeterMode() { return (int)round(clamp(_AEMeter, 0.0, 3.0)); }   // 0 Scene, 1 Subject, 2 Focus Highlights, 3 Depth Matrix

    // Scene, Subject and Focus Highlights (EV to add, before Lowest / Highest Correction)
    float AEClassic(float upSign, float depthFlip)
    {
        float aspect = _ScreenParams.x / _ScreenParams.y;
        float2 halfExt;
        GetFrame(aspect, halfExt);
        float hist[AE_BINS];
        float fhist[AE_BINS];
        [unroll] for (int b0 = 0; b0 < AE_BINS; b0++) { hist[b0] = 0.0; fhist[b0] = 0.0; }
        int mode = AEMeterMode();
        bool fhi = mode == 2 && DepthUsable();
        bool subj = (mode == 1 || fhi) && DepthUsable();
        float zf = 1.0;
        if (subj) zf = max(DofFocusDistance(upSign), 0.05);
        // Focus Highlights: how far from the focus distance (in log2 of distance) still counts
        // as in focus: blur under 0.4% of the frame height with Depth of Field on, else ~10%
        float tol = 0.15;
        if (fhi && DofActive())
        {
            DofLens L = DofSetup(float2(0.5, 0.5), upSign);
            float x = min(0.004 * _ScreenParams.y / max(L.K, 1e-4), 0.9);
            tol = 0.5 * log2((1.0 + x) / (1.0 - x));
        }
        tol = clamp(tol, 0.04, 1.0);
        uint grid = fhi ? 32u : (uint)AE_GRID;
        float hidden = BackdropActive() ? BackdropHidesFrom() : 1e9;               // only what's still seen counts
        float hsum = 0.0, sw = 0.0, sl = 0.0, fsum = 0.0;
        const float binW = (AE_HI - AE_LO) / AE_BINS;
        [loop]
        for (uint t = 0u; t < grid * grid; t++)
        {
            float2 f = (float2(t % grid, t / grid) + 0.5) / grid - 0.5;            // -0.5 .. 0.5
            float2 g = 0.5 + f * 2.0 * halfExt;                                    // visible frame only
            float L = dot(SampleGrab(g), float3(0.2126, 0.7152, 0.0722));
            float lg = log2(max(L, 1e-6));
            float wc = 1.0 - dot(f, f);                                            // centre 1, corners 0.5
            if (DofDepth(g, depthFlip) > hidden) wc = 0.0;                         // the backdrop's
            int bin = (int)clamp((lg - AE_LO) / binW, 0.0, AE_BINS - 1.0);
            hist[bin] += wc;
            hsum += wc;
            if (subj)
            {
                float d = log2(DofDepth(g, depthFlip) / zf);                       // sky: huge
                float w = exp(-6.0 * d * d) * wc;                                  // half weight at about +-35% of the focus distance
                sw += w;
                sl += w * lg;
                float q = d / tol;
                float wf = saturate(2.0 * (1.0 - q * q));                          // full inside 0.7 tol, none past tol
                if (wc <= 0.0) wf = 0.0;
                fhist[bin] += wf;
                fsum += wf;
            }
        }
        float lo = 0.40 * hsum, hi = 0.95 * hsum, clipAt = (1.0 - clamp(_AEClip, 0.5, 100.0) * 0.01) * hsum;
        float fTop = clamp(_AEClip, 0.5, 50.0) * 0.01 * fsum;                      // in-focus weight allowed above white (at most half)
        float acc = 0.0, tw = 0.0, tl = 0.0, lClip = AE_HI;
        bool clipFound = false;
        [loop]
        for (int b = 0; b < AE_BINS; b++)
        {
            float c = hist[b];
            float a1 = acc + c;
            float take = max(0.0, min(a1, hi) - max(acc, lo));
            tw += take;
            tl += take * (AE_LO + (b + 0.5) * binW);
            if (!clipFound && a1 >= clipAt && c > 0.0)
            {
                lClip = AE_LO + (b + 1.0) * binW;                                  // top of that bin
                clipFound = true;
            }
            acc = a1;
        }
        // Focus Highlights: from the top down, the level with fTop of the in-focus weight above
        // it (interpolated inside its bin, so the exposure moves smoothly)
        float lHi = AE_LO;
        float above = 0.0;
        bool hiFound = false;
        [loop]
        for (int bh = AE_BINS - 1; bh >= 0; bh--)
        {
            float c = fhist[bh];
            if (!hiFound && c > 0.0 && above + c >= fTop)
            {
                lHi = AE_LO + (bh + 1.0 - saturate((fTop - above) / c)) * binW;
                hiFound = true;
            }
            above += c;
        }
        float meanLog = tw > 0.0 ? tl / tw : log2(0.18);
        if (subj && !fhi && sw > 1e-4)
            meanLog = lerp(meanLog, sl / sw, saturate(sw / (0.03 * hsum)));
        float ev = log2(0.18) - meanLog + _AEComp;
        if (_AEClip < 99.5)
            ev = min(ev, -_CamExposure - lClip);           // white here = the camera Exposure's white
        if (fhi && hiFound)
        {
            // the in-focus highlight lands on the camera Exposure's white; Compensation shifts it
            float evHi = -_CamExposure - lHi + _AEComp;
            ev = lerp(ev, evHi, saturate(fsum / (0.01 * max(hsum, 1e-3))));       // full once ~1% of the frame is in focus
        }
        return hsum > 0.5 ? ev : 0.0;                                              // nothing but backdrop: leave it
    }

    // ---- Depth Matrix: an 8 x 8 grid of zones (4 x 4 samples each), each with its log-average
    // brightness and log-average depth. Zones are judged only by depth, never by where they
    // sit or how bright they are:
    //   - Subject zones (near the subject distance) count most; the rest fall off smoothly
    //     with depth; sky / far plane zones count very little (whatever their colour).
    //   - Target: middle grey, moved part of the way (Preserve Scene Brightness) toward the scene's own
    //     brightness, so dark worlds stay dark and bright ones stay bright.
    //   - The subject goes to the target. What then clips (the weighted 96% brightness above
    //     white) or is crushed (the 4% one more than 7 EV below white; sky zones don't count
    //     for this end, so a black sky never lifts the picture) is pulled back by Highlight
    //     Priority: 1 = all the clipped highlights, 0 = all the crushed shadows, 0.5 = half of
    //     each. The subject wins: it moves at most 2 EV from its target and its own range
    //     stays inside. Zones are averages, so small lamps / neon / emissive spots may clip
    //     without pulling the exposure down.
    // Subject distance (Meter Subject): Auto = Follow Focus with Depth of Field on, else the
    // AF point if it's been moved off the centre, else Nearest Subject. Follow Focus = the
    // focus distance (Autofocus's with it on, else Focus Distance). AF Point = the depth
    // under the AF point. Nearest Subject = the nearest group of at least 3 zones of similar
    // depth in the middle of the frame. Whole Frame = no subject.
    #define AEDM_N 8
    #define AEDM_S 4
    #define AEDM_RANGE 7.0

    // Weighted percentile (0..1) of the 64 zone values: hist holds the weights in AE_BINS
    // bins over AE_LO..AE_HI, total = their sum. Interpolated inside the bin.
    float AEHistPercentile(float hist[AE_BINS], float total, float p)
    {
        const float binW = (AE_HI - AE_LO) / AE_BINS;
        float want = saturate(p) * total;
        float acc = 0.0, r = AE_LO + 0.5 * (AE_HI - AE_LO);
        bool found = false;
        [loop]
        for (int b = 0; b < AE_BINS; b++)
        {
            float c = hist[b];
            if (!found && c > 0.0 && acc + c >= want)
            {
                r = AE_LO + (b + saturate((want - acc) / c)) * binW;
                found = true;
            }
            acc += c;
        }
        return r;
    }

    // The Depth Matrix exposure. For Show AE Map it also describes zone `want` (0..63):
    // info = (weight / the largest zone weight, subject weight 0..1, flags: 1 sky, 2 in the
    // highlight end (top 4% by weight), 4 in the shadow end (bottom 4%, sky excluded),
    // 8 highlights are pulling the exposure down, 16 shadows are lifting it, 32 subject found).
    float AEDepthMatrixCore(float upSign, float depthFlip, uint want, out float3 info)
    {
        float aspect = _ScreenParams.x / _ScreenParams.y;
        float2 halfExt;
        GetFrame(aspect, halfExt);
        const float binW = (AE_HI - AE_LO) / AE_BINS;
        const float SKY = 20.0;                                                    // log2 depth of the sky
        float hidden = BackdropActive() ? BackdropHidesFrom() : 1e9;               // only what's still seen counts
        float zl[AEDM_N * AEDM_N];      // log2 brightness (log-average)
        float zd[AEDM_N * AEDM_N];      // log2 depth (log-average of the non-sky samples; SKY if mostly sky)
        float zc[AEDM_N * AEDM_N];      // centre weight
        [unroll] for (int i0 = 0; i0 < AEDM_N * AEDM_N; i0++) { zl[i0] = 0.0; zd[i0] = 0.0; zc[i0] = 0.0; }
        [loop]
        for (uint z = 0u; z < (uint)(AEDM_N * AEDM_N); z++)
        {
            uint zx = z % (uint)AEDM_N, zy = z / (uint)AEDM_N;
            float sl = 0.0, sd = 0.0, nd = 0.0, nv = 0.0;
            [loop]
            for (uint k = 0u; k < (uint)(AEDM_S * AEDM_S); k++)
            {
                float2 cell = float2(zx * AEDM_S + k % (uint)AEDM_S, zy * AEDM_S + k / (uint)AEDM_S) + 0.5;
                float2 f = cell / (AEDM_N * AEDM_S) - 0.5;
                float2 g = 0.5 + f * 2.0 * halfExt;                                // visible frame only
                float L = dot(SampleGrab(g), float3(0.2126, 0.7152, 0.0722));
                float dz = DofDepth(g, depthFlip);
                float seen = dz > hidden ? 0.0 : 1.0;
                sl += seen * log2(max(L, 1e-6));
                nv += seen;
                if (dz < 1e5 && seen > 0.5) { sd += log2(max(dz, 1e-3)); nd += 1.0; }
            }
            float2 fz = (float2(zx, zy) + 0.5) / AEDM_N - 0.5;
            zl[z] = sl / max(nv, 1.0);
            zd[z] = nd >= max(0.5 * nv, 1.0) ? sd / max(nd, 1.0) : SKY;
            zc[z] = (1.0 - dot(fz, fz)) * nv / (AEDM_S * AEDM_S);                  // centre 1, corners 0.5; less with backdrop in it
        }

        // Subject distance (log2 m)
        int src = (int)round(clamp(_AEMeterSubj, 0.0, 4.0));
        if (src == 0)
        {
            bool afMoved = abs(_DofAFX - 0.5) > 0.02 || abs(_DofAFY - 0.5) > 0.02;
            src = DofActive() ? 1 : (afMoved ? 2 : 3);
        }
        bool hasSubj = src != 4;
        float ls = 0.0;
        if (src == 1) ls = log2(max(DofFocusDistance(upSign), 0.05));
        if (src == 2) ls = log2(max(AFDistance(upSign), 0.05));
        if (src == 3)
        {
            // nearest zone in the middle 6 x 6 with at least 2 more zones (anywhere) within
            // about +-20% of its depth, so a railing or a stray branch doesn't count
            float best = SKY;
            [loop]
            for (uint c = 0u; c < (uint)(AEDM_N * AEDM_N); c++)
            {
                uint cx = c % (uint)AEDM_N, cy = c / (uint)AEDM_N;
                bool mid = cx >= 1u && cx <= (uint)AEDM_N - 2u && cy >= 1u && cy <= (uint)AEDM_N - 2u;
                if (!mid || zd[c] >= SKY - 0.5 || zd[c] >= best) continue;
                float n = 0.0;
                [loop]
                for (uint j = 0u; j < (uint)(AEDM_N * AEDM_N); j++)
                    n += abs(zd[j] - zd[c]) < 0.26 ? 1.0 : 0.0;
                if (n >= 3.0) best = zd[c];
            }
            hasSubj = best < SKY - 0.5;
            ls = best;
        }

        // Weights and statistics
        float hAll[AE_BINS];
        float hSub[AE_BINS];
        float hGnd[AE_BINS];            // without the sky (for the shadow end)
        [unroll] for (int b0 = 0; b0 < AE_BINS; b0++) { hAll[b0] = 0.0; hSub[b0] = 0.0; hGnd[b0] = 0.0; }
        float wSum = 0.0, wl = 0.0, sSum = 0.0, sl2 = 0.0, gSum = 0.0;
        float wMax = 1e-4, wantW = 0.0, wantWs = 0.0, wantL = 0.0;
        bool wantSky = false;
        [loop]
        for (uint q = 0u; q < (uint)(AEDM_N * AEDM_N); q++)
        {
            bool sky = zd[q] >= SKY - 0.5;
            float d = zd[q] - ls;
            float ws = (hasSubj && !sky) ? exp(-4.0 * d * d) : 0.0;               // half weight at about +-35% of the subject distance
            float w = zc[q] * (sky ? 0.08 : (hasSubj ? 0.15 + 0.85 * ws : 1.0));
            wMax = max(wMax, w);
            if (q == want)
            {
                wantW = w;
                wantWs = ws;
                wantL = zl[q];
                wantSky = sky;
            }
            int bin = (int)clamp((zl[q] - AE_LO) / binW, 0.0, AE_BINS - 1.0);
            hAll[bin] += w;
            wSum += w;
            wl += w * zl[q];
            if (!sky) { hGnd[bin] += w; gSum += w; }
            float wsz = ws * zc[q];
            hSub[bin] += wsz;
            sSum += wsz;
            sl2 += wsz * zl[q];
        }
        float La = wl / max(wSum, 1e-4);                                           // the scene's weighted log-average
        bool subjOk = hasSubj && sSum >= 1.5;                                      // about 2 zones' worth
        float Ls = subjOk ? sl2 / sSum : La;
        float lo = gSum > 1e-4 ? AEHistPercentile(hGnd, gSum, 0.04) : AEHistPercentile(hAll, wSum, 0.04);
        float hi = AEHistPercentile(hAll, wSum, 0.96);
        float sLo = subjOk ? AEHistPercentile(hSub, sSum, 0.10) : lo;
        float sHi = subjOk ? AEHistPercentile(hSub, sSum, 0.90) : hi;

        float W = -_CamExposure;                                                   // log2 of the camera's white
        float grey = W + log2(0.18);
        float target = grey + saturate(_AEMood) * clamp(La - grey, -6.0, 3.0);    // Preserve Scene Brightness
        float evS = target - Ls;
        float over = max(hi + evS - W, 0.0);                                      // stops of highlights clipped at evS
        float under = max(W - AEDM_RANGE - lo - evS, 0.0);                       // stops of shadows crushed at evS
        float hp = saturate(_AEHiPri);
        float ev = evS - hp * over + (1.0 - hp) * under;
        float sMin = max(W - AEDM_RANGE - sLo, evS - 2.0);                        // the subject wins
        float sMax = min(W - sHi, evS + 2.0);
        ev = sMin <= sMax ? clamp(ev, sMin, sMax) : clamp(ev, evS - 2.0, evS + 2.0);
        uint fl = (wantSky ? 1u : 0u) | (wantL >= hi - 0.5 * binW ? 2u : 0u)
                | (!wantSky && wantL <= lo + 0.5 * binW ? 4u : 0u)
                | (over > 0.0 && hp > 0.01 ? 8u : 0u) | (under > 0.0 && hp < 0.99 ? 16u : 0u) | (subjOk ? 32u : 0u);
        info = float3(wantW / wMax, subjOk ? wantWs : 0.0, (float)fl);
        return wSum > 0.02 ? ev : 0.0;                                             // nothing but backdrop: leave it
    }


    // Show AE Map: on in the camera preview with Auto Exposure on and Depth Matrix metering
    bool AEMapOn()
    {
        return _AEMap > 0.5 && AEReadoutOn() && AEMeterMode() == 3 && DepthUsable();
    }

    // The exposure to apply (EV). With Depth Matrix it also describes zone `want` for Show AE
    // Map (info, see AEDepthMatrixCore; 0 otherwise). Call it ONCE per shader: each call
    // inlines the whole meter, and two copies crash Unity's shader compiler.
    float AEExposure(float upSign, float depthFlip, uint want, out float3 info)
    {
        bool dm = AEMeterMode() == 3 && DepthUsable();
        float ev = 0.0;
        info = float3(0.0, 0.0, 0.0);
        if (dm) ev = AEDepthMatrixCore(upSign, depthFlip, want, info) + _AEComp;  // (if, not ?:, so only one meter runs)
        else    ev = AEClassic(upSign, depthFlip);
        return clamp(ev, _AEMin, _AEMax);
    }

    // This frame's stamp, as the meter pass writes it (ms, wrapping at 65536)
    float AEStamp() { return (float)(((uint)floor(_Time.y * 1000.0)) & 65535u); }

    // Exposure hysteresis (like a camera's AE): a change smaller than AE_START is ignored; once
    // it moves, it keeps going until it's within AE_SETTLE of the reading. Stops hunting.
    #define AE_START 0.3
    #define AE_SETTLE 0.05
    #define AE_MIRROR_DZ 0.5    // EV: dead zone around the anchor while a mirror is in the shot
    // Compensation as the meter stores it (byte 7: -4..+4 EV as 0..255)
    uint AECompByte() { return (uint)round(saturate((_AEComp + 4.0) / 8.0) * 255.0); }

    // Byte k of the meter (alpha of the first grab row), 0..255
    uint AEMeterByte(uint k)
    {
        float2 s = 1.0 / _ScreenParams.xy;
        return (uint)round(PicTap(float2((k + 0.5) * s.x, 0.5 * s.y)).a * 255.0 - 0.25);
    }

    // The previous reading, from the named grab (_LensFXAEMeter): the meter pass runs before
    // this frame's named grab, so it still holds the last frame's 10 bytes. False if it holds
    // something else (no grab yet, another view's picture, a reused texture): the check fails.
    // diag = what it found: 1 grab big enough, 2 byte 0 is 90, 4 checksum right, 32 written
    // by the camera preview, 64 grab is this view's size, 128 written by a photo capture.
    // carried: read the copy the carry pass put in row 0 (via _GrabTexture) instead of the
    // named grab itself.
    bool AEPrevReading(bool carried, out float ev, out float stamp, out uint flags, out uint comp, out uint diag)
    {
        ev = 0.0;
        stamp = 0.0;
        flags = 0u;
        comp = 0u;
        diag = 0u;
        bool ok = false;
        uint gw = 0u, gh = 0u;
        _LensFXAEMeter.GetDimensions(gw, gh);
        if (gw == (uint)round(_ScreenParams.x) && gh == (uint)round(_ScreenParams.y)) diag |= 64u;
        if (gw >= 16u && gh >= 1u)
        {
            uint b[10];
            [unroll] for (int k = 0; k < 10; k++)
                b[k] = carried ? AEMeterByte((uint)k)
                               : (uint)round(saturate(_LensFXAEMeter.Load(int3(k, 0, 0)).a) * 255.0 - 0.25);
            uint x = 195u;
            [unroll] for (int j = 1; j < 9; j++) x ^= b[j];
            ok = b[0] == 90u && b[9] == x;
            diag |= 1u | (b[0] == 90u ? 2u : 0u) | (b[9] == x ? 4u : 0u);
            if (ok) diag |= ((b[6] & 8u) != 0u ? 32u : 0u) | ((b[6] & 16u) != 0u ? 128u : 0u);
            ev = (((b[1] << 8) | b[2]) / 65535.0) * 20.0 - 10.0;
            stamp = (float)((b[4] << 8) | b[5]);
            flags = b[6];
            comp = b[7];
        }
        return ok;
    }

    // AE carry: LensFX's first pass copies the named grab's 10 bytes into row 0 of the frame
    // (pixels 0-9) before any of its own grabs; pixel 10 = what it found there: in the camera
    // 0xA0 | 1 intact | 2 the camera's size | 4 relayed by a mirror view; in a mirror view
    // 0xB0 | 1 intact (the relay marker). The meter reads the copy from the next unnamed grab.
    #define AE_CARRY_W 11.0
    bool AECarryPixel(float2 px) { return _AEOn > 0.5 && px.y < 0.5 && px.x < AE_CARRY_W; }

    // The exposure the game uses this frame (before LensFX Controller): the meter's value,
    // smoothed from the last frame's reading when that worked, else this frame's raw reading.
    float AEInGameEV(out bool valid, out bool smoothed)
    {
        float ev = 0.0;
        valid = false;
        smoothed = false;
        if (AEMeterByte(0u) == 90u)
        {
            ev = (((AEMeterByte(1u) << 8) | AEMeterByte(2u)) / 65535.0) * 20.0 - 10.0;
            valid = true;
            smoothed = (AEMeterByte(6u) & 1u) != 0u;
        }
        return ev;
    }

    // Lens pass: the exposure gain: what the meter pass decided (smoothed, held by AE Lock, or
    // this frame's raw reading), 1 if none.
    float AEGain()
    {
        float g = 1.0;
        if (_AEOn > 0.5)
        {
            bool valid, smoothed;
            float ev = AEInGameEV(valid, smoothed);
            if (valid) g = exp2(ev);                                 // else no alpha channel to carry it
        }
        return g;
    }

    // Show AE Map (camera preview, Depth Matrix): what the meter weighed, zone by zone, over a
    // dimmed grey picture. Colour = role: green = subject (by how much it counts as subject),
    // amber = the rest of the ground, blue = sky. Strength = the zone's weight (vivid counts
    // most, grey hardly at all), also shown by the white bar along each zone's bottom edge.
    // Red stripes = the highlight end (the brightest 4% by weight), purple = the shadow end;
    // bold while that end is actually moving the exposure (Highlight Priority), faint if not.
    // ---------------------------------------------------------------- HDR Photo
    // One VRChat photo (an 8-bit PNG) that holds the scene's light from 2^-14 to 2^6 times the
    // camera's white; LensFX Controller turns it into a DNG half as wide and high. Captures
    // only. The photo is split into quarters, each a half-size copy of the frame (2 x 2 pixels
    // averaged as light, before any coding):
    //   top left      the plain picture, to recognise the photo by, over a chart (below)
    //   top right     t = (log2(light) + 14) / 20, per channel
    //   bottom left   t as a zigzag 8 times as fine: tri(8t), tri(z) = 1 - |z mod 2 - 1|
    //   bottom right  tri(64t)
    // Zigzags have no jumps, so small errors stay small. The values are stored as gamma coded
    // levels between HDR_LO and HDR_HI only: away from black, white and strong colors, where a
    // world's color grading would clip them. VRChat's Exposure (applied later) is divided out.
    // The chart, along the bottom of the top left quarter, has every combination of 17 levels of
    // red, green and blue: from it the app learns what the camera and the world did to the
    // colors, and undoes it. A row of 64 light / dark cells above it marks the photo as packed
    // and shows which way up it is.
    float _HDRPhoto;
    #define HDR_LO 0.25
    #define HDR_HI 0.8
    static const uint2 HDR_MARK = uint2(0xA5C3965Au, 0x1EE178B4u);
    // _HDRPhoto: 0 off, else the app's photo size: a view whose longer side is over _HDRPhoto *
    // 8192 pixels is a photo. VRChat doesn't mark every photo with camera mode 3 (one taken with
    // the camera streaming came out as mode 1 or 2), but photos are larger than the preview.
    bool HDRPhotoOn()
    {
        bool big = max(_ScreenParams.x, _ScreenParams.y) > _HDRPhoto * 8192.0;
        return _HDRPhoto > 0.01 && (_VRChatCameraMode > 2.5 || (_VRChatCameraMode > 0.5 && big));
    }
    // Gamma coded level -> what to output so the saved photo has that level
    float3 HDRLevel(float3 c)
    {
        float3 lin = c <= 0.04045 ? c / 12.92 : pow(max((c + 0.055) / 1.055, 1e-6), 2.4);
        return lin * exp2(-_CamExposure);
    }
    float3 HDRTri(float3 z) { return 1.0 - abs(z - 2.0 * floor(0.5 * z) - 1.0); }
    // px = this pixel counted from the picture's top left corner; light = the 2 x 2 average for
    // it (1 = the camera's white)
    float3 HDRPack(float2 px, float2 tile, float3 light)
    {
        float2 q = px - tile * floor(px / tile);
        int quarter = (int)(px.x >= tile.x) + 2 * (int)(px.y >= tile.y);
        float3 t = saturate((log2(max(light, 1e-9)) + 14.0) / 20.0);
        float3 v = t;
        if (quarter == 2) v = HDRTri(8.0 * t);
        if (quarter == 3) v = HDRTri(64.0 * t);
        float3 level = lerp(HDR_LO, HDR_HI, v);
        if (quarter == 0)
        {
            float3 look = light / (1.0 + light);                        // plain picture, no bright glare
            level = HDR_HI * (look <= 0.0031308 ? 12.92 * look : 1.055 * pow(max(look, 1e-6), 1.0 / 2.4) - 0.055);
            float s = max(floor(tile.x / 289.0), 1.0);                  // a chart cell, in pixels
            float2 cell = floor(float2(q.x, q.y - (tile.y - 17.0 * s)) / s);
            if (cell.y >= 0.0 && cell.x < 289.0)
            {
                float b = floor(cell.x / 17.0);
                level = lerp(HDR_LO, HDR_HI, float3(cell.x - 17.0 * b, cell.y, b) / 16.0);
            }
            float2 m = floor(float2(q.x, q.y - (tile.y - 21.0 * s)) / (4.0 * s));
            if (m.y == 0.0 && m.x < 64.0)
            {
                uint k = (uint)m.x;
                uint bits = k < 32u ? HDR_MARK.x : HDR_MARK.y;
                level = ((bits >> (k & 31u)) & 1u) != 0u ? HDR_HI : HDR_LO;
            }
        }
        return HDRLevel(level);
    }

    // Reminders, on a dark plate in the upper part of the frame: "PRECAPTURE ON - 1440P" (the
    // stream's size) with a red dot, "HDR ON - 4K" (the DNG's size) with an amber one, or both.
    // LensFX Controller shows them for a second when the camera opens. Camera preview only.
    // _PreCapNote = (precapture + 8 * HDR) / 64, each 0 = not shown, 1-6 = the size in
    // NOTE_SIZES, 7 = shown without a size. 1 (older apps) = precapture without a size.
    float _PreCapNote;
    // 5 x 7 letters, 5 bits a row from the top, leftmost lowest: " PRECATUONHDK-0124578"
    static const uint2 NOTE_FONT[21] = {
        uint2(0x00000000u, 0x0u), uint2(0x4217C62Fu, 0x0u), uint2(0x5257C62Fu, 0x4u),
        uint2(0xC217843Fu, 0x7u), uint2(0xA210862Eu, 0x3u), uint2(0x631FC62Eu, 0x4u),
        uint2(0x0842109Fu, 0x1u), uint2(0xA318C631u, 0x3u), uint2(0xA318C62Eu, 0x3u),
        uint2(0x639AD671u, 0x4u), uint2(0x631FC631u, 0x4u), uint2(0xE318C62Fu, 0x3u),
        uint2(0x52519531u, 0x4u), uint2(0x000F8000u, 0x0u), uint2(0xA33AE62Eu, 0x3u),
        uint2(0x884210C4u, 0x3u), uint2(0xC444422Eu, 0x7u), uint2(0x11F4A988u, 0x2u),
        uint2(0xA3083C3Fu, 0x3u), uint2(0x8422221Fu, 0x0u), uint2(0xA317462Eu, 0x3u)
    };
    static const uint NOTE_PRECAP[13] = { 1u, 2u, 3u, 4u, 5u, 1u, 6u, 7u, 2u, 3u, 0u, 8u, 9u };
    static const uint NOTE_HDR[6] = { 10u, 11u, 2u, 0u, 8u, 9u };
    static const uint NOTE_DASH[3] = { 0u, 13u, 0u };
    static const uint NOTE_SIZES[40] = {       // "", 540P, 720P, 1080P, 1440P, 4K, 8K, ""
        0u, 0u, 0u, 0u, 0u,
        18u, 17u, 14u, 1u, 0u,
        19u, 16u, 14u, 1u, 0u,
        15u, 14u, 20u, 14u, 1u,
        15u, 17u, 17u, 14u, 1u,
        17u, 12u, 0u, 0u, 0u,
        20u, 12u, 0u, 0u, 0u,
        0u, 0u, 0u, 0u, 0u
    };
    static const int NOTE_SIZE_LEN[8] = { 0, 4, 4, 5, 5, 2, 2, 0 };
    int NoteLength(bool hdr, uint size)                                 // letters in a line
    {
        int n = NOTE_SIZE_LEN[size];
        return (hdr ? 6 : 13) + (n > 0 ? 3 + n : 0);
    }
    uint NoteLetter(bool hdr, uint size, int k)
    {
        int first = hdr ? 6 : 13;
        uint c = 0u;
        [branch]
        if (k < first) c = hdr ? NOTE_HDR[min(k, 5)] : NOTE_PRECAP[min(k, 12)];
        else if (k < first + 3) c = NOTE_DASH[k - first];
        else c = NOTE_SIZES[size * 5u + (uint)min(k - first - 3, 4)];
        return c;
    }
    float3 ApplyPreCapNote(float3 col, float2 uv, float upPic)
    {
        float3 r = col;
        uint code = (uint)round(saturate(_PreCapNote) * 64.0);
        if (code >= 64u) code = 7u;
        uint pre = code & 7u, hdr = code >> 3;
        [branch]
        if (code > 0u && _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5)
        {
            float2 halfExt;
            GetFrame(_ScreenParams.x / _ScreenParams.y, halfExt);
            // In cells: a margin of 4, the dot (7), a gap of 3, the letters (6 each), a margin of 3;
            // 11 a line
            int len = max(pre > 0u ? NoteLength(false, pre) : 0, hdr > 0u ? NoteLength(true, hdr) : 0);
            float2 plate = float2(17 + 6 * len, pre > 0u && hdr > 0u ? 26.0 : 15.0);
            float cell = max(floor(min(0.0065 * _ScreenParams.y, 1.6 * halfExt.x * _ScreenParams.x / plate.x)), 1.0);
            float2 c = (uv - 0.5) * _ScreenParams.xy;
            c.y = c.y * upPic - 0.6 * halfExt.y * _ScreenParams.y;     // y up, from the plate's middle
            float2 q = float2(c.x, -c.y) / cell + 0.5 * plate;         // cells from its top left corner
            if (all(q >= 0.0) && all(q < plate))
            {
                float white = exp2(-_CamExposure);                     // VRChat's Exposure comes after this
                r = lerp(col, 0.0, 0.7);
                bool second = q.y >= 13.0 && pre > 0u && hdr > 0u;
                bool isHdr = second || pre == 0u;
                float2 p = float2(q.x, q.y - (second ? 11.0 : 0.0));   // in its line
                float dot01 = saturate((3.5 - length(p - 7.5)) * cell + 0.5);
                r = lerp(r, (isHdr ? float3(1.0, 0.5, 0.02) : float3(1.0, 0.05, 0.03)) * white, dot01);
                int2 t = (int2)floor(p) - int2(14, 4);
                uint size = isHdr ? hdr : pre;
                if (t.x >= 0 && t.y >= 0 && t.y < 7)
                {
                    uint letter = (uint)t.x / 6u, x = (uint)t.x % 6u;
                    if (x < 5u && (int)letter < NoteLength(isHdr, size))
                    {
                        uint2 g = NOTE_FONT[NoteLetter(isHdr, size, (int)letter)];
                        uint bit = (uint)t.y * 5u + x;
                        uint on = bit < 32u ? (g.x >> bit) & 1u : (g.y >> (bit - 32u)) & 1u;
                        if (on != 0u) r = white;
                    }
                }
            }
        }
        return r;
    }

    // ---- Framing guide: with "Enable with Holding Left Alt" on and the key up, the app sends the
    // Distortion and Mustache that wait for it here. The camera preview (still unbent) then shows
    // the outline of what the bent picture will hold; with _GuideDark everything outside is darker.
    float _GuideDistortion, _GuideMustache, _GuidePhoto, _GuideDark;
    bool GuideOn()
    {
        // _GuidePhoto = the photos' longer side / 16384 (+ 0.5: larger ones are photos as well).
        // VRChat doesn't mark every photo as one (see HDRPhotoOn), so their size tells.
        float side = max(_ScreenParams.x, _ScreenParams.y);
        float photo = frac(_GuidePhoto * 2.0) * 8192.0;
        bool isPhoto = photo > 100.0 && (abs(side - photo) < 8.0 || (_GuidePhoto > 0.5 && side > photo));
        return max(abs(_GuideDistortion), abs(_GuideMustache)) > 0.002 && !isPhoto
            && _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;
    }
    // How far outside the bent picture's outline this pixel of the unbent one is, in pixels
    // (negative = inside). From the centre towards the pixel, the bent picture holds everything up
    // to the farthest place its own pixels look at, out to the edge of its frame.
    float GuideOutside(float2 pix, float theta, float fit, float2 halfExt, float corner)
    {
        float len = max(length(pix), 1e-3);
        float2 dir = pix / len;
        // The frame's edge that way: the image's own edge, or a (tilted) bar's
        float2 e = 0.5 * _ScreenParams.xy / max(abs(dir), 1e-5);
        float edge = min(e.x, e.y);
        float2 t = abs(FramePixels(0.5 + dir / _ScreenParams.xy));
        if (halfExt.y < 0.4999) edge = min(edge, halfExt.y * _ScreenParams.y / max(t.y, 1e-5));
        else if (halfExt.x < 0.4999) edge = min(edge, halfExt.x * _ScreenParams.x / max(t.x, 1e-5));
        float reach = 0.0;
        [loop]
        for (int i = 1; i <= 16; i++)
        {
            float r = edge * i / 16.0;
            float r2 = (r * r) / (corner * corner);
            reach = max(reach, r * fit * (DistortKOf(_GuideDistortion, r2, theta) + _GuideMustache * r2 * r2));
        }
        return len - reach;
    }
    float3 ApplyGuide(float3 col, float2 uv)
    {
        float3 r = col;
        [branch]
        if (GuideOn())
        {
            // The same numbers as the Lens pass. Its Zoom and Shift are in the preview already
            float2 halfExt;
            GetFrame(_ScreenParams.x / _ScreenParams.y, halfExt);
            float corner = length((_FitLensToFrame > 0.5 ? halfExt : float2(0.5, 0.5)) * _ScreenParams.xy);
            float theta = BarrelThetaOf(_GuideDistortion);
            float fit = _AutoFit > 0.5 ? 1.0 / max(DistortKOf(_GuideDistortion, 1.0, theta) + _GuideMustache, 1.0) : 1.0;
            float2 pix = (uv - 0.5) * _ScreenParams.xy;
            float o = GuideOutside(pix, theta, fit, halfExt, corner);
            float2 g = float2(GuideOutside(pix + float2(0.5, 0.0), theta, fit, halfExt, corner)
                            - GuideOutside(pix - float2(0.5, 0.0), theta, fit, halfExt, corner),
                              GuideOutside(pix + float2(0.0, 0.5), theta, fit, halfExt, corner)
                            - GuideOutside(pix - float2(0.0, 0.5), theta, fit, halfExt, corner));
            float d = o / max(length(g), 1.0);                             // real distance: the outline can be steep
            float w = max(_ScreenParams.y / 1080.0, 0.7);                  // the line is 2 pixels wide at 1080p
            // Towards a corner the outline shoots out so quickly that this is wrong in the middle:
            // near the outline means that it runs between here and a place a line's width away
            float n = 0.0, h = 2.5 * w + 1.0;
            n += GuideOutside(pix + float2(h, 0.0), theta, fit, halfExt, corner) > 0.0 ? 1.0 : 0.0;
            n += GuideOutside(pix - float2(h, 0.0), theta, fit, halfExt, corner) > 0.0 ? 1.0 : 0.0;
            n += GuideOutside(pix + float2(0.0, h), theta, fit, halfExt, corner) > 0.0 ? 1.0 : 0.0;
            n += GuideOutside(pix - float2(0.0, h), theta, fit, halfExt, corner) > 0.0 ? 1.0 : 0.0;
            if (o < 0.0 ? n < 0.5 : n > 3.5) d = o < 0.0 ? -1000.0 : 1000.0;
            r = lerp(col, col * 0.5, saturate(d + 0.5) * saturate(_GuideDark));
            r = lerp(r, 0.0, 0.6 * saturate(2.5 * w - abs(d) + 0.5));      // a dark edge, for bright worlds
            r = lerp(r, exp2(-_CamExposure).xxx, saturate(w - abs(d) + 0.5));      // white after the camera's Exposure
        }
        return r;
    }

    float3 ApplyAEMap(float3 col, float2 uv, float upSign)
    {
        float3 r = col;
        if (AEMapOn())
        {
            float aspect = _ScreenParams.x / _ScreenParams.y;
            float2 halfExt;
            GetFrame(aspect, halfExt);
            float2 f = (uv - 0.5) / (2.0 * halfExt) + 0.5;
            if (f.x >= 0.0 && f.y >= 0.0 && f.x < 1.0 && f.y < 1.0)
            {
                float2 zf = f * AEDM_N;
                uint2 zi = (uint2)floor(zf);
                uint z = zi.y * (uint)AEDM_N + zi.x;
                float wn = AEMeterByte(AEMAP_X0 + 3u * z) / 255.0;
                float ws = AEMeterByte(AEMAP_X0 + 3u * z + 1u) / 255.0;
                uint fl = AEMeterByte(AEMAP_X0 + 3u * z + 2u);
                float gain = exp2(_CamExposure);
                float y = dot(Rec709Encode(col * gain), float3(0.2126, 0.7152, 0.0722));
                float3 grey = (0.2 + 0.6 * saturate(y)).xxx;                 // display values
                float3 tint = lerp(float3(1.0, 0.62, 0.15), float3(0.25, 1.0, 0.35), saturate(ws * 1.5));
                if ((fl & 1u) != 0u) tint = float3(0.3, 0.6, 1.0);
                float a = 0.12 + 0.88 * wn;
                float3 c = lerp(grey * 0.7, grey * tint * 1.6, a);
                float2 pix = uv * _ScreenParams.xy;
                float period = max(4.0, 14.0 * _ScreenParams.y / 1080.0);
                bool stripe = frac((pix.x + pix.y) / period) < 0.3;
                bool stripe2 = frac((pix.x - pix.y) / period) < 0.3;
                if ((fl & 2u) != 0u && stripe)
                    c = lerp(c, float3(1.0, 0.12, 0.1), (fl & 8u) != 0u ? 0.9 : 0.35);
                if ((fl & 4u) != 0u && stripe2)
                    c = lerp(c, float3(0.7, 0.2, 1.0), (fl & 16u) != 0u ? 0.9 : 0.35);
                // zone grid and weight bars
                float2 zpx = AEDM_N / (2.0 * halfExt * _ScreenParams.xy);        // one pixel in zone units
                float2 fz = frac(zf);
                float fromBottom = upSign > 0.0 ? fz.y : 1.0 - fz.y;
                if (fromBottom < 0.09 && fromBottom > zpx.y * 2.0 && fz.x > zpx.x * 3.0 && fz.x < 1.0 - zpx.x * 3.0)
                    c = (fz.x - zpx.x * 3.0) / max(1.0 - zpx.x * 6.0, 1e-3) < wn ? float3(0.95, 0.95, 0.95) : float3(0.08, 0.08, 0.08);
                if (fz.x < zpx.x || fz.y < zpx.y) c = float3(0.0, 0.0, 0.0);
                r = GammaToLinearSpace(saturate(c)) / gain;
            }
        }
        return r;
    }

    // ---------------------------------------------------------------- screen-space reflections
    // Classic SSR (Stage 1; Stochastic, Stage 2, is further down and shares its march), in one pass right after LensFX's first unnamed grab (so the AE meter,
    // AO and everything after see the reflections). Unnamed grabs only: a mirror in the shot
    // can't take them (checked in game). Per pixel: surface direction from
    // depth, view ray reflected, marched across the screen through the depth texture (1/z
    // interpolated, jittered start, binary refinement), the hit's colour from the grab (blurred
    // by Roughness), faded at the frame edge and towards Max Distance. Misses can fall back to
    // the reflection probe (Probe Fill; it's the probe where the avatar stands). Floor Only keeps
    // it to surfaces facing up. Everything runs in grab-space view coordinates (ViewPos), whose
    // projection back to the screen is exact.
    float _SSRStrength, _SSRRough, _SSRFloorOnly, _SSRProbe, _SSRQuality01, _SSRDist01;
    int SSRSteps() { return (int)round(16.0 * exp2(2.0 * saturate(_SSRQuality01))); }      // 16 .. 64
    float SSRMaxDist() { return exp2(saturate(_SSRDist01) * log2(75.0)); }                  // 1 .. 75 m
    // A grab-space view direction in world space (y up), via UNITY_MATRIX_V
    float3 SSRWorldDir(float3 v, float upSign)
    {
        float3 nv = float3(v.x, v.y * upSign, -v.z);
        return normalize(mul(nv, (float3x3)UNITY_MATRIX_V));
    }
    float2 SSRProject(float3 Q, float2 proj) { return Q.xy / Q.z * proj * 0.5 + 0.5; }
    // Interleaved gradient noise (Jimenez 2014): the march's start jitter
    float SSRNoise(float2 px) { return frac(52.9829189 * frac(dot(px, float2(0.06711056, 0.00583715)))); }
    // March from P along R (grab-space view). hitG = the hit's grab UV, hitDist = metres along the
    // ray. False on a miss (left the frame, passed behind everything, or ran out of distance).
    bool SSRTrace(float3 P, float3 R, float depthFlip, float2 proj, float maxDist, int steps, float jitter,
                  out float2 hitG, out float hitDist)
    {
        hitG = float2(0.5, 0.5);
        hitDist = maxDist;
        float nearZ = _ProjectionParams.y * 2.0;
        float L = maxDist;
        if (R.z < -1e-4) L = min(L, (nearZ - P.z) / R.z);         // stop before the near plane
        float3 E = P + R * max(L, 1e-3);
        float2 g0 = SSRProject(P, proj), g1 = SSRProject(E, proj);
        float2 d = g1 - g0;
        float tMax = 1.0;                                          // clip the line to the frame
        if (d.x > 1e-6)  tMax = min(tMax, (1.0 - g0.x) / d.x);
        if (d.x < -1e-6) tMax = min(tMax, -g0.x / d.x);
        if (d.y > 1e-6)  tMax = min(tMax, (1.0 - g0.y) / d.y);
        if (d.y < -1e-6) tMax = min(tMax, -g0.y / d.y);
        tMax = max(tMax, 0.0);
        float lenPx = length(d * _ScreenParams.xy) * tMax;
        int n = (int)clamp(ceil(lenPx / 3.0), 2.0, (float)steps);  // no finer than one step per 3 px
        float iz0 = 1.0 / P.z, iz1 = 1.0 / E.z;
        float tPrev = 0.0;
        bool hit = false;
        float tHit = 0.0, zHit = P.z;
        [loop]
        for (int k = 0; k < n; k++)
        {
            float t = tMax * (k + jitter + 0.5) / n;
            float2 g = g0 + d * t;
            float rz = 1.0 / lerp(iz0, iz1, t);
            float sz = SceneEyeDepth(g, depthFlip);
            float thick = 0.1 + 0.04 * rz;
            if (rz > sz && rz - sz < thick && lenPx * t > 1.5)
            {
                // binary refinement between the last step in front and this one
                float a = tPrev, b = t;
                [unroll]
                for (int j = 0; j < 5; j++)
                {
                    float m = 0.5 * (a + b);
                    float mz = 1.0 / lerp(iz0, iz1, m);
                    if (mz > SceneEyeDepth(g0 + d * m, depthFlip)) b = m; else a = m;
                }
                tHit = b;
                zHit = 1.0 / lerp(iz0, iz1, b);
                hit = true;
                break;
            }
            tPrev = t;
        }
        if (hit)
        {
            hitG = g0 + d * tHit;
            hitDist = distance(P, ViewPos(hitG, zHit, proj));
        }
        return hit;
    }
    // The surface at grab UV g: view position, direction, and how much it reflects (Floor Only).
    // False for the sky and for surfaces that don't reflect.
    bool SSRSurface(float2 g, float upSign, float depthFlip, float2 proj, out float3 P, out float3 N, out float mask)
    {
        float z = SceneEyeDepth(g, depthFlip);
        P = ViewPos(g, z, proj);
        N = float3(0, 0, -1);
        mask = 0.0;
        if (z < _ProjectionParams.z * 0.98)
        {
            N = ReconstructNormal(g, P, depthFlip, proj);
            mask = _SSRFloorOnly > 0.5 ? smoothstep(0.8, 0.92, SSRWorldDir(N, upSign).y) : 1.0;
        }
        return mask > 0.0;
    }
    // Reflections fade at the frame's edge and towards Max Distance
    float SSRFade(float2 hitG, float hitDist, float maxDist)
    {
        float2 e = min(hitG, 1.0 - hitG);
        return saturate(min(e.x, e.y) * 12.0) * (1.0 - smoothstep(0.7 * maxDist, maxDist, hitDist));
    }
    // The reflection mix: hitCol where rays hit (share hitW), the probe where they missed (Probe
    // Fill). rgb = reflected colour, a = how much of it to use.
    float4 SSRMix(float3 hitCol, float hitW, float3 P, float3 N, float mask, float upSign)
    {
        float4 res = float4(0, 0, 0, 0);
        float3 V = normalize(P);
        float fres = 0.25 + 0.75 * pow(1.0 - saturate(dot(-V, N)), 4.0);
        float probeW = (1.0 - hitW) * saturate(_SSRProbe);
        float3 probeCol = float3(0, 0, 0);
        if (probeW > 0.0)
        {
            float4 pc = UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0, SSRWorldDir(reflect(V, N), upSign), saturate(_SSRRough) * 6.0);
            probeCol = DecodeHDR(pc, unity_SpecCube0_HDR);
        }
        float tw = hitW + probeW;
        if (tw > 1e-4)
        {
            res.rgb = (hitCol * hitW + probeCol * probeW) / tw;
            res.a = saturate(saturate(_SSRStrength) * fres * mask * tw);
        }
        return res;
    }
    // Classic: one mirror ray, the hit blurred by Roughness
    float4 SSRShade(float2 g, float2 px, float upSign, float depthFlip)
    {
        float4 res = float4(0, 0, 0, 0);
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float3 P, N;
        float mask;
        if (SSRSurface(g, upSign, depthFlip, proj, P, N, mask))
        {
            float rough = saturate(_SSRRough);
            float maxDist = SSRMaxDist();
            float2 hitG;
            float hitDist;
            // start a hair off the surface so the ray doesn't find its own pixel
            bool hit = SSRTrace(P + N * (0.002 * P.z), reflect(normalize(P), N), depthFlip, proj, maxDist, SSRSteps(), SSRNoise(px), hitG, hitDist);
            float3 hitCol = float3(0, 0, 0);
            float hitW = 0.0;
            if (hit)
            {
                hitW = SSRFade(hitG, hitDist, maxDist);
                // Roughness: the GGX lobe's footprint at the hit, in pixels (golden-angle disc)
                float hz = max(SceneEyeDepth(hitG, depthFlip), 0.05);
                float rPx = min(rough * rough * hitDist * proj.y * _ScreenParams.y * 0.5 / hz, 48.0);
                hitCol = RawGrab(hitG);
                if (rPx > 0.75)
                {
                    float rot = SSRNoise(px + 17.0) * 6.2831853;
                    [unroll]
                    for (int s = 1; s <= 8; s++)
                    {
                        float a = s * 2.39996323 + rot;
                        float2 o = float2(cos(a), sin(a)) * rPx * sqrt(s / 8.0) / _ScreenParams.xy;
                        hitCol += RawGrab(hitG + o);
                    }
                    hitCol /= 9.0;
                }
            }
            res = SSRMix(hitCol, hitW, P, N, mask, upSign);
        }
        return res;
    }

    // ---- Stage 2, stochastic reflections, all within one frame (nothing kept between frames):
    //  1. Trace pass: every reflecting pixel follows one ray, picked at random from the
    //     directions a surface this rough reflects (GGX visible normals, Heitz 2018), and stores
    //     only how far it went, in alpha (SSREncode).
    //  2. An unnamed grab: the picture plus those distances.
    //  3. Resolve pass: each pixel also uses its neighbours' rays (Stachowiak 2015). A
    //     neighbour's direction isn't stored: its random numbers come from its pixel position,
    //     so the ray can be worked out again, and the distance gives the hit. Each ray is
    //     weighted by how well it fits this pixel's own reflection.
    // The random numbers repeat in a small tile, as wide as the window of neighbours, so every
    // window holds the same complete, evenly spread set: that leaves far less noise than random
    // ones (measured in lensfx/tests/sssr_noise_check.py).
    float _SSRStoch, _SSRShare;
    // Window and tile width, log2: 4 x 4, 8 x 8 or 16 x 16 rays shared (Shared Rays). Photos go
    // one level up; frames above 4K stop at 8 x 8 so one photo can't stall the graphics card.
    uint SSRTileLog()
    {
        float lv = 2.0 + round(saturate(_SSRShare) * 2.0) + (_VRChatCameraMode > 2.5 ? 1.0 : 0.0);
        float top = _ScreenParams.x * _ScreenParams.y > 9.0e6 ? 3.0 : 4.0;
        return (uint)min(lv, top);
    }
    float SSRAlpha() { float r = saturate(_SSRRough); return max(r * r, 0.002); }
    // This pixel's two random numbers: a point of the R2 sequence, neighbours far apart in it
    float2 SSRRandom(float2 px, uint tileLog)
    {
        uint x = (uint)px.x, y = (uint)px.y, k = 0u;
        [loop]
        for (uint i = 0u; i < tileLog; i++)
        {
            uint bx = (x >> (tileLog - 1u - i)) & 1u, by = (y >> (tileLog - 1u - i)) & 1u;
            k |= (((bx ^ by) << 1) | by) << (2u * i);
        }
        return frac(0.5 + k * float2(0.75487767, 0.56984029)) * float2(0.95, 1.0);   // 0.95: trims the lobe's far tail
    }
    void SSRBasis(float3 n, out float3 t, out float3 b)
    {
        float s = n.z >= 0.0 ? 1.0 : -1.0;
        float a = -1.0 / (s + n.z);
        float c = n.x * n.y * a;
        t = float3(1.0 + s * n.x * n.x * a, s * c, -s * n.x);
        b = float3(c, s + n.y * n.y * a, -n.y);
    }
    // A reflected direction for view direction V (towards the camera), GGX visible normals.
    // T, B, N: SSRBasis of the surface.
    float3 SSRSampleDir(float3 V, float3 T, float3 B, float3 N, float al, float2 u)
    {
        float3 ve = float3(dot(V, T), dot(V, B), max(dot(V, N), 1e-4));
        float3 vh = normalize(float3(al * ve.x, al * ve.y, ve.z));
        float l2 = dot(vh.xy, vh.xy);
        float3 t1 = l2 > 1e-9 ? float3(-vh.y, vh.x, 0.0) / sqrt(max(l2, 1e-9)) : float3(1, 0, 0);
        float3 t2 = cross(vh, t1);
        float r = sqrt(u.x), ph = 6.2831853 * u.y;
        float a = r * cos(ph), b = r * sin(ph), s = 0.5 * (1.0 + vh.z);
        b = (1.0 - s) * sqrt(saturate(1.0 - a * a)) + s * b;
        float3 h = a * t1 + b * t2 + sqrt(saturate(1.0 - a * a - b * b)) * vh;
        h = normalize(float3(al * h.x, al * h.y, max(h.z, 1e-5)));
        float3 hv = h.x * T + h.y * B + h.z * N;
        return 2.0 * dot(V, hv) * hv - V;
    }
    // x: how strongly direction l reflects towards V (GGX, height-correlated Smith, times N.l,
    // no Fresnel), y: how likely SSRSampleDir picks it
    float2 SSRLobe(float3 V, float3 N, float3 l, float al)
    {
        float nl = dot(N, l), nv = max(dot(N, V), 1e-4);
        float nh = saturate(dot(N, normalize(V + l)));
        float a2 = al * al;
        float q = nh * nh * (a2 - 1.0) + 1.0;
        float d = a2 / max(3.14159265 * q * q, 1e-12);
        float lv = sqrt(a2 + (1.0 - a2) * nv * nv), ll = sqrt(a2 + (1.0 - a2) * nl * nl);
        float g1 = 2.0 * nv / (nv + lv);
        float g2 = 2.0 * nl * nv / max(nl * lv + nv * ll, 1e-7);
        return nl > 0.0 ? float2(d * g2, d * g1) / (4.0 * nv) : float2(0.0, 1.0);
    }
    // Alpha: 0..0.9 = a hit (square root of its distance, finer up close), 1 = the ray missed,
    // 2 = this pixel doesn't reflect. Everything reads as a miss if alpha can't be stored.
    float SSREncode(float dist, float maxDist) { return 0.9 * sqrt(saturate(dist / maxDist)); }
    float SSRDecode(float a, float maxDist) { float t = a / 0.9; return t * t * maxDist; }
    float SSRStochTrace(float2 g, float2 px, float upSign, float depthFlip)
    {
        float a = 2.0;
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float3 P, N;
        float mask;
        if (SSRSurface(g, upSign, depthFlip, proj, P, N, mask))
        {
            a = 1.0;
            float3 T, B;
            SSRBasis(N, T, B);
            float3 l = SSRSampleDir(-normalize(P), T, B, N, SSRAlpha(), SSRRandom(px, SSRTileLog()));
            if (dot(l, N) > 0.0)
            {
                float maxDist = SSRMaxDist();
                float2 hitG;
                float hitDist;
                if (SSRTrace(P + N * (0.002 * P.z), l, depthFlip, proj, maxDist, SSRSteps(), SSRNoise(px), hitG, hitDist))
                    a = SSREncode(hitDist, maxDist);
            }
        }
        return a;
    }
    float4 SSRStochResolve(float2 g, float2 px, float upSign, float depthFlip)
    {
        float4 res = float4(0, 0, 0, 0);
        float2 proj = float2(abs(UNITY_MATRIX_P._m00), abs(UNITY_MATRIX_P._m11));
        float3 P, N;
        float mask;
        if (SSRSurface(g, upSign, depthFlip, proj, P, N, mask))
        {
            float al = SSRAlpha(), maxDist = SSRMaxDist();
            uint tileLog = SSRTileLog();
            uint w = 1u << tileLog;
            float3 T, B;
            SSRBasis(N, T, B);
            float3 V = -normalize(P);
            float white = exp2(-_CamExposure);
            // One ray stands for its share of the lobe: its colour is averaged over that much of
            // the picture, so a small bright light doesn't turn into separate dots
            float cone = al * proj.y * _ScreenParams.y * 0.5 * 2.4 / w;
            float coneMax = 0.02 * _ScreenParams.y;
            float3 cSum = float3(0, 0, 0);
            float cW = 0.0, hitSum = 0.0, wSum = 0.0;
            [loop]
            for (uint j = 0u; j < w * w; j++)
            {
                float2 qpx = px + float2(j % w, j / w) - 0.5 * w;
                float2 qg = (qpx + 0.5) / _ScreenParams.xy;
                if (all(qpx >= 0.0) && all(qpx < _ScreenParams.xy) && !AECarryPixel(qpx))
                {
                    float qa = tex2Dlod(_GrabTexture, float4(qg, 0, 0)).a;
                    float3 Q = ViewPos(qg, SceneEyeDepth(qg, depthFlip), proj);
                    // only neighbours on the same surface (they share this pixel's direction)
                    if (qa < 1.5 && abs(dot(Q - P, N)) < 0.01 * P.z + 0.005)
                    {
                        float3 Vq = -normalize(Q);
                        float3 l = SSRSampleDir(Vq, T, B, N, al, SSRRandom(qpx, tileLog));
                        float pdf = SSRLobe(Vq, N, l, al).y;
                        float3 dir = l, c = float3(0, 0, 0);
                        float fade = 0.0;
                        if (qa < 0.95)
                        {
                            float dist = SSRDecode(qa, maxDist);
                            float3 H = Q + N * (0.002 * Q.z) + l * dist;
                            if (H.z > 0.01)
                            {
                                float2 hg = SSRProject(H, proj);
                                dir = normalize(H - P);
                                fade = SSRFade(hg, dist, maxDist);
                                float rp = min(cone * dist / H.z, coneMax);
                                if (rp > 0.75)
                                {
                                    float rot = SSRNoise(qpx + 17.0) * 1.5707963;
                                    float2 o1, o2;
                                    sincos(rot, o1.y, o1.x);
                                    o1 *= rp / _ScreenParams.xy;
                                    o2 = float2(-o1.y * _ScreenParams.y, o1.x * _ScreenParams.x) * 0.5 / _ScreenParams.xy;
                                    c = 0.25 * (tex2Dlod(_GrabTexture, float4(saturate(hg + o1), 0, 0)).rgb
                                              + tex2Dlod(_GrabTexture, float4(saturate(hg - o1), 0, 0)).rgb
                                              + tex2Dlod(_GrabTexture, float4(saturate(hg + o2), 0, 0)).rgb
                                              + tex2Dlod(_GrabTexture, float4(saturate(hg - o2), 0, 0)).rgb);
                                }
                                else c = tex2Dlod(_GrabTexture, float4(saturate(hg), 0, 0)).rgb;
                            }
                        }
                        float wt = min(SSRLobe(V, N, dir, al).x / max(pdf, 1e-6), 4.0);
                        wSum += wt;
                        hitSum += wt * fade;
                        // very bright hits count a little less, so single ones don't stand out
                        float wc = wt * fade / (1.0 + 0.25 * max(c.r, max(c.g, c.b)) / white);
                        cSum += c * wc;
                        cW += wc;
                    }
                }
            }
            res = SSRMix(cSum / max(cW, 1e-6), wSum > 1e-5 ? saturate(hitSum / wSum) : 0.0, P, N, mask, upSign);
        }
        return res;
    }

    // ---------------------------------------------------------------- readout watermark
    // Camera preview: the autofocus distance, auto exposure and the in-game smoothing's
    // diagnosis go to LensFX Controller through the Spout stream. VRChat's stream drops alpha,
    // and VRChat's Exposure, the world's post-processing (tone mapping, grading, dithering) and
    // the 8-bit conversion all move single pixel values, so the 64 bits are spread as a faint
    // watermark over the whole frame: each horizontal pixel pair belongs to one bit (by a hash
    // of its position) and is nudged +-1 level (of 255, against the camera's white) in opposite
    // directions, the sign set by the bit and a second hash bit. The app adds up
    // (left - right) x sign over the thousands of pairs of each bit: the picture cancels out,
    // the nudge doesn't. Bars, flat or clipped areas just add nothing, so letterboxing, the
    // vignette or the metering overlays can't block it. Invisible in practice; never in photos.
    //   Bits 0-3 flags (1 AF, 2 AE, 4 AE smoothed in game, 8 diagnosis), 4-19 AF distance
    //   (0..1 on Manual Focus's log scale), 20-35 AE (EV -10..+10), 36-51 diagnosis (2 named
    //   grab holds the camera's meter, 8 named grab exists, 4 the Rescue pass draws, 16 smoothed from the last frame's
    //   reading, 32 adjusting, 64 held by AE Lock, 1 held: a mirror is in the shot; bits 8-15 = meter byte 8, what the meter
    //   pass found in the named grab BEFORE this frame's grab: see AEPrevReading),
    //   52-55 tag 1010, 56-63 check (XOR of the other 7 bytes and 0x5A).
    #define WM_AMP 1.0
    float _PerfOn;

    bool SideNote()
    {
        bool n = SideWantsNamed();
        [branch] if (n) n = SideBlocks();
        return n;
    }
    bool WMOn()
    {
        bool preview = _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;
        return preview && ((_DofAF > 0.5 && (DofActive() || PopFollowOn())) || AEReadoutOn() || _PerfOn > 0.25
                           || (BackdropWanted() && !DepthUsable()) || gPic == 2 || SideNote());
    }

    uint WMHash(uint x, uint y)
    {
        uint h = (x * 0x9E3779B1u) ^ (y * 0x85EBCA77u + 0x632BE5ABu);
        h ^= h >> 15;
        h *= 0x2C1B3C6Du;
        h ^= h >> 12;
        h *= 0x297A2D39u;
        h ^= h >> 15;
        return h;
    }

    uint2 WMPayloadMain(float upSign, float depthFlip)
    {
        uint flags = 0u, af = 0u, ae = 0u, dg = 0u;
        if (_DofAF > 0.5 && (DofActive() || PopFollowOn()))
        {
            float f = AFDistance(upSign);
            af = (uint)round(saturate(log2(max(f, 0.1) / 0.1) / log2(1000.0)) * 65535.0);
            flags |= 1u;
        }
        if (AEReadoutOn())
        {
            bool valid, smoothed;
            float ev = AEInGameEV(valid, smoothed);
            if (valid)
            {
                ae = (uint)round(saturate((ev + 10.0) / 20.0) * 65535.0);
                flags |= smoothed ? 6u : 2u;
            }
            uint gw = 0u, gh = 0u;
            _LensFXAEMeter.GetDimensions(gw, gh);
            bool grabOk = gw >= 16u && gh >= 1u;
            uint g0 = grabOk ? (uint)round(saturate(_LensFXAEMeter.Load(int3(0, 0, 0)).a) * 255.0 - 0.25) : 0u;
            bool fb = (AEMeterByte(6u) & 1u) != 0u;
            uint mf = AEMeterByte(6u);
            dg = (g0 == 90u ? 2u : 0u) | (grabOk ? 8u : 0u) | (fb ? 16u : 0u) | ((mf & 2u) != 0u ? 32u : 0u)
               | ((mf & 4u) != 0u ? 64u : 0u) | ((mf & 32u) != 0u ? 1u : 0u) | (AEMeterByte(8u) << 8);
            flags |= 8u;
        }
        if (BackdropWanted() && !DepthUsable())              // tells the app why the backdrop doesn't show
        {
            dg |= 128u;
            flags |= 8u;
        }
        if (gPic == 2)                                       // the Rescue pass is drawing
        {
            dg |= 4u;
            flags |= 8u;
        }
        uint lo = flags | (af << 4) | ((ae & 4095u) << 20);
        uint hi = (ae >> 12) | (dg << 4) | ((SideNote() ? 14u : 10u) << 20);      // 14: see SideBlocks
        uint c = (lo & 255u) ^ ((lo >> 8) & 255u) ^ ((lo >> 16) & 255u) ^ (lo >> 24)
               ^ (hi & 255u) ^ ((hi >> 8) & 255u) ^ ((hi >> 16) & 255u) ^ 90u;
        return uint2(lo, hi | (c << 24));
    }
    // Performance Monitor record (tag 1101): the game's frame time in microseconds. lo 0-19 this
    // frame's, lo 20-31 and hi 0-7 Unity's smoothed one.
    uint2 WMPerf()
    {
        uint d = (uint)clamp(round(unity_DeltaTime.x * 1e6), 0.0, 1048575.0);
        uint s = (uint)clamp(round(unity_DeltaTime.z * 1e6), 0.0, 1048575.0);
        uint lo = d | ((s & 4095u) << 20);
        uint hi = (s >> 12) | (13u << 20);
        uint c = (lo & 255u) ^ ((lo >> 8) & 255u) ^ ((lo >> 16) & 255u) ^ (lo >> 24)
               ^ (hi & 255u) ^ ((hi >> 8) & 255u) ^ ((hi >> 16) & 255u) ^ 90u;
        return uint2(lo, hi | (c << 24));
    }
    // The Performance Monitor takes turns with the readouts (8 a second), or has it alone while it measures.
    uint2 WMPayload(float upSign, float depthFlip)
    {
        uint2 P;
        if (_PerfOn > 0.75 || (_PerfOn > 0.25 && frac(_Time.y * 4.0) < 0.5)) P = WMPerf();
        else P = WMPayloadMain(upSign, depthFlip);
        return P;
    }

    // The watermark's nudge for this pixel (col = what it would show). upSign / depthFlip as
    // the readout uses them: from the grab UV against the screen UV.
    float3 WMApply(float3 col, float2 uv, float upSign, float depthFlip)
    {
        float3 r = col;
        if (WMOn())
        {
            float2 px = floor(uv * _ScreenParams.xy);
            float rowFromTop = upSign > 0.0 ? _ScreenParams.y - 1.0 - px.y : px.y;
            uint pairX = ((uint)px.x) >> 1;
            if (pairX * 2u + 1u < (uint)_ScreenParams.x)
            {
                uint h = WMHash(pairX, (uint)rowFromTop);
                uint b = h & 63u;
                uint2 P = WMPayload(upSign, depthFlip);
                uint bit = b < 32u ? ((P.x >> b) & 1u) : ((P.y >> (b - 32u)) & 1u);
                float d = (((h >> 6) & 1u) != 0u ? 1.0 : -1.0) * (bit != 0u ? 1.0 : -1.0)
                        * ((((uint)px.x) & 1u) != 0u ? -1.0 : 1.0);
                float Wt = exp2(-_CamExposure);                          // the camera's white
                float3 c = max(col, 0.0) / Wt;
                float3 v = pow(c, 1.0 / 2.2);
                float3 v2 = max(v + d * WM_AMP / 255.0, 0.0);
                r = lerp(Wt * pow(v2, 2.2), col, step(1.0, c));         // clipped channels stay
            }
        }
        return r;
    }

    // ---------------------------------------------------------------- Calibrate World (Neutralize World Grading)
    // The world's color grading comes after LensFX. To undo it, the app has LensFX show a chart of
    // known colors, reads from the Spout stream what the world made of them, and sends back a
    // correction (WorldFix) that LensFX applies before the grading.
    // The chart: 102 x 51 cells on the middle 75% of the frame, 18 tiles of 17 x 17. Tiles 0-16:
    // blue level = the tile, red across, green down. Tile 17: a fixed pattern of light and dark
    // cells that says which way up it is; its last three rows are inverted where the bits of the
    // phase are set. Phases (_Calib * 8): 1 and 4 = the colors up to white, 2 = those above it
    // (small, on black, so a world's bloom stays small), 3 = flat gray (for the vignette),
    // 5 = the gray card's reading (CardCode), 6 = like 1, but with the correction as it is right
    // now: to show other people what it does (Show Calibration Chart), 7 = what's in focus (FocusBit).
    float _WorldFix;
    float _WF00, _WF01, _WF02, _WF03, _WF04, _WF05, _WF06, _WF07,
          _WF08, _WF09, _WF10, _WF11, _WF12, _WF13, _WF14, _WF15,
          _WF16, _WF17, _WF18, _WF19, _WF20, _WF21, _WF22, _WF23,
          _WF24, _WF25, _WF26, _WF27, _WF28, _WF29, _WF30, _WF31,
          _WF32, _WF33, _WF34, _WF35, _WF36, _WF37, _WF38, _WF39,
          _WF40, _WF41, _WF42, _WF43, _WF44, _WF45, _WF46, _WF47;
    static const float CAL_CODES[17] = { 0.0, 0.0833333, 0.1666667, 0.25, 0.3333333, 0.4166667, 0.5,
        0.5833333, 0.6666667, 0.75, 0.8333333, 0.9166667, 1.0, 1.17, 1.5, 1.9, 2.4 };    // gamma coded, 1 = white
    bool CalibOn() { return _Calib > 0.05; }
    float3 GammaToLight(float3 c)
    {
        float3 k = max(c, 0.0);
        return k <= 0.04045 ? k / 12.92 : pow((k + 0.055) / 1.055, 2.4);
    }
    float3 LightToGamma(float3 x)
    {
        float3 k = max(x, 0.0);
        return k <= 0.0031308 ? k * 12.92 : 1.055 * pow(max(k, 1e-6), 1.0 / 2.4) - 0.055;
    }
    // Gray card (phase 5): LensFXGrayCard.shader painted a 2 x 2 check of 18% and 9% gray, lit
    // where the card is, in the middle of the picture. The light's color goes to the app as black
    // and white cells, which no color grading can change: red, green and blue as log2 (-16..8) in
    // 16 bits each, 1 = "that is the card" (+ a fixed pattern), and a check sum.
    uint2 CardCode()
    {
        float3 q[4];
        [unroll] for (int k = 0; k < 4; k++)
            q[k] = max(tex2Dlod(_GrabTexture, float4(0.5 + (k & 1 ? 0.02 : -0.02), 0.5 + (k & 2 ? 0.02 : -0.02), 0, 0)).rgb, 0.0);
        float3 a = 0.5 * (q[0] + q[3]), b = 0.5 * (q[1] + q[2]);
        float la = dot(a, 1.0), lb = dot(b, 1.0), hi = max(la, lb), lo = min(la, lb);
        float pair = la > lb ? dot(abs(q[0] - q[3]), 1.0) : dot(abs(q[1] - q[2]), 1.0);
        bool ok = hi > 1e-5 && lo > 0.35 * hi && lo < 0.7 * hi && pair < 0.05 * hi;
        float3 light = (la > lb ? a : b) / 0.18;
        uint3 v = (uint3)round(saturate((log2(max(light, 1e-9)) + 16.0) / 24.0) * 65535.0);
        uint f = 84u + (ok ? 1u : 0u);
        uint sum = (v.x & 255u) + (v.x >> 8u) + (v.y & 255u) + (v.y >> 8u) + (v.z & 255u) + (v.z >> 8u) + f + 90u;
        return uint2(v.x | (v.y << 16u), v.z | (f << 16u) | ((sum & 255u) << 24u));
    }

    // Auto WB at Focus (phase 7): the app switches a private white light on and off and compares. What it
    // needs goes out as black and white cells, one bit each: tiles 0-14 hold 105 spots around the focus
    // point (41 bits each, 7 to a tile), tiles 15 and 16 where things are.
    // A spot: red, green, blue as log2 (-16..8) in 12 bits each; 3 = in focus, 1 = close to it (the same
    // subject, most likely), 0 = neither; a check.
    float _FLLevel, _FL0, _FL1, _FL2, _FL3, _FL4, _FL5;
    #define FOCUS_SPOTS 105
    // The focus point in the grab, and the depth there (m)
    float3 FocusSpot(float upPic)
    {
        float3 at = float3(0.5, 0.5, max(DofFocusDistance(upPic), 0.05));
        if (_DofAF > 0.5)
        {
            float2 af = float2(saturate(_DofAFX), saturate(_DofAFY));
            af.y = upPic > 0.0 ? 1.0 - af.y : af.y;
            float sc;
            at.xy = LensSourceUV(af, upPic, sc);
        }
        return at;
    }
    uint2 FocusSample(uint k, float upPic)
    {
        float3 at = FocusSpot(upPic);
        float res = _ScreenParams.y;
        // A spiral, denser towards the focus point, up to 1.2 m from it
        float reach = min(_DofAF > 0.5 ? 0.35 : 0.45, 0.6 * abs(UNITY_MATRIX_P._m11) / at.z);
        float a = 2.3999632 * k, d = reach * pow((k + 0.5) / FOCUS_SPOTS, 0.75);
        float2 one = float2(_ScreenParams.y / _ScreenParams.x, 1.0);                     // a frame height in UV
        float2 g = at.xy + float2(cos(a), sin(a)) * d * one;
        // In focus: as sharp as Focus Highlights asks for, else within about 10%
        float tol = 0.15;
        if (_DofOn > 0.5)
        {
            DofLens L = DofSetup(float2(0.5, 0.5), upPic);
            float x = min(0.004 * res / max(L.K, 1e-4), 0.9);
            tol = clamp(0.5 * log2((1.0 + x) / (1.0 - x)), 0.04, 0.15);
        }
        float3 sum = 0.0;
        float off = 0.0;
        [unroll]
        for (int n = 0; n < 5; n++)
        {
            float2 q = g + float2(n == 1 ? 1.0 : n == 2 ? -1.0 : 0.0, n == 3 ? 1.0 : n == 4 ? -1.0 : 0.0) * 0.003 * one;
            sum += max(tex2Dlod(_GrabTexture, float4(q, 0, 0)).rgb, 0.0);
            off = max(off, any(q < 0.0) || any(q > 1.0) ? 9.0 : abs(log2(max(SceneEyeDepth(q, upPic), 0.01) / at.z)));
        }
        uint kind = !DepthUsable() ? 0u : off < tol ? 3u : off < 0.25 ? 1u : 0u;
        uint3 v = (uint3)round(saturate((log2(max(sum * 0.2, 1e-9)) + 16.0) / 24.0) * 4095.0);
        uint check = (v.x + 3u * v.y + 5u * v.z + kind + 1u) % 7u;
        return uint2(v.x | (v.y << 12u) | (v.z << 24u), (v.z >> 8u) | (kind << 4u) | (check << 6u));
    }
    // 14 words and their check: what's on (+ the light's level), the focus distance, where the light should
    // aim and stand (world, m; 2 m in front of the focus point, or at the camera if that's nearer), and
    // where it's been told to
    uint FocusWord(uint n, float upPic)
    {
        float3 at = FocusSpot(upPic);
        float3 ray = float3((at.x - 0.5) * 2.0 / abs(UNITY_MATRIX_P._m00), (at.y - 0.5) * upPic * 2.0 / abs(UNITY_MATRIX_P._m11), -1.0) * at.z;
        float3 way = mul(ray, (float3x3)UNITY_MATRIX_V);
        float3 aim = _WorldSpaceCameraPos + way;
        float3 stand = aim - normalize(way) * min(length(way), 2.0);
        uint w[14] = {
            0xA7u | ((DepthUsable() ? 1u : 0u) | (_DofAF > 0.5 ? 2u : 0u) | (_DofOn > 0.5 ? 4u : 0u)) << 8u | (uint)round(saturate(_FLLevel) * 65535.0) << 16u,
            asuint(at.z), asuint(aim.x), asuint(aim.y), asuint(aim.z), asuint(stand.x), asuint(stand.y), asuint(stand.z),
            asuint(_FL0), asuint(_FL1), asuint(_FL2), asuint(_FL3), asuint(_FL4), asuint(_FL5) };
        uint sum = 0u;
        [unroll] for (uint k = 0u; k < 14u; k++) sum = sum * 31u + w[k];
        return n < 14u ? w[min(n, 13u)] : n == 14u ? sum : 0u;
    }
    bool FocusBit(uint tile, uint2 t, float upPic)
    {
        uint n = t.y * 17u + t.x;
        uint bits;
        [branch]
        if (tile < 15u)
        {
            uint2 w = FocusSample(tile * 7u + min(n / 41u, 6u), upPic);
            uint b = n % 41u;
            bits = n > 286u ? 0u : (b < 32u ? w.x : w.y) >> (b & 31u);
        }
        else
        {
            n += (tile - 15u) * 289u;
            bits = FocusWord(n >> 5u, upPic) >> (n & 31u);
        }
        return (bits & 1u) != 0u;
    }

    float3 CalibChart(float2 uv, float upPic)
    {
        uint phase = (uint)round(_Calib * 8.0);
        float2 at = (float2(uv.x, upPic > 0.0 ? 1.0 - uv.y : uv.y) - 0.125) / 0.75 * float2(102.0, 51.0);
        float3 code = phase == 3u ? 0.5 : 0.25;                         // around the chart
        if (all(at >= 0.0) && at.x < 102.0 && at.y < 51.0)
        {
            uint2 cell = (uint2)at;
            uint2 t = cell % 17u;
            uint blue = cell.y / 17u * 6u + cell.x / 17u;
            if (blue < 17u)
            {
                uint top = max(max(t.x, t.y), blue);
                float2 mid = abs(frac(at) - 0.5);
                bool show = phase == 2u ? top > 12u && max(mid.x, mid.y) < 0.22 : top <= 12u;
                if (phase == 5u)
                {
                    // 4 x 4 bits of 4 x 4 cells in every tile, 4 tiles for all of it, 4 times over
                    uint2 b = min(t / 4u, 3u), words = CardCode();
                    uint n = (blue % 4u) * 16u + b.y * 4u + b.x;
                    code = (((n < 32u ? words.x : words.y) >> (n % 32u)) & 1u) != 0u ? 0.75 : 0.25;
                }
                else if (phase == 7u) code = FocusBit(blue, t, upPic) ? 0.75 : 0.25;
                else if (phase != 3u) code = show ? float3(CAL_CODES[t.x], CAL_CODES[t.y], CAL_CODES[blue]) : 0.0;
            }
            else
            {
                uint bit = WMHash(t.x, t.y) & 1u;
                if (t.y >= 14u) bit ^= (phase >> (t.y - 14u)) & 1u;
                code = bit != 0u ? 0.75 : 0.25;
            }
        }
        return GammaToLight(code) * exp2(-_CamExposure);                // VRChat's Exposure comes after this
    }

    // One curve of the correction: 12 even steps, smooth between them, straight on at the ends
    float WorldCurve(float t01, int channel)
    {
        float y[36] = {
            _WF12, _WF13, _WF14, _WF15, _WF16, _WF17,
            _WF18, _WF19, _WF20, _WF21, _WF22, _WF23,
            _WF24, _WF25, _WF26, _WF27, _WF28, _WF29,
            _WF30, _WF31, _WF32, _WF33, _WF34, _WF35,
            _WF36, _WF37, _WF38, _WF39, _WF40, _WF41,
            _WF42, _WF43, _WF44, _WF45, _WF46, _WF47 };
        float t = saturate(t01) * 11.0;
        int i = min((int)t, 10), o = channel * 12;
        float g = t - i;
        float b = y[o + i], d = y[o + i + 1];
        float a = i > 0 ? y[o + max(i - 1, 0)] : 2.0 * b - d;
        float e = i < 10 ? y[o + min(i + 2, 11)] : 2.0 * d - b;
        return b + 0.5 * g * (d - a + g * (2.0 * a - 5.0 * b + 4.0 * d - e + g * (3.0 * (b - d) + e - a)));
    }
    // The picture as it has to be for the world's grading to turn it back into itself: light ->
    // matrix -> a curve per channel -> matrix. The rows of the matrices add up to 1.
    float3 WorldFix(float3 col)
    {
        float3 r = col;
        [branch]
        if (_WorldFix > 0.001)
        {
            float3 x = max(col, 0.0) * exp2(_CamExposure);              // 1 = the camera's white
            float3 s = saturate(x);
            float3 m = float3(dot(s, float3(1.0 - _WF00 - _WF01, _WF00, _WF01)),
                              dot(s, float3(_WF02, 1.0 - _WF02 - _WF03, _WF03)),
                              dot(s, float3(_WF04, _WF05, 1.0 - _WF04 - _WF05)));
            float3 c = LightToGamma(m), k;
            [unroll] for (int n = 0; n < 3; n++) k[n] = WorldCurve(c[n], n);
            k = GammaToLight(k);
            float3 o = float3(dot(k, float3(1.0 - _WF06 - _WF07, _WF06, _WF07)),
                              dot(k, float3(_WF08, 1.0 - _WF08 - _WF09, _WF09)),
                              dot(k, float3(_WF10, _WF11, 1.0 - _WF10 - _WF11)));
            float3 y = lerp(LightToGamma(x), min(LightToGamma(o), 1.9), _WorldFix);
            r = GammaToLight(y) * exp2(-_CamExposure);
        }
        return r;
    }
    // The chart as the camera shows it
    float3 CalibPicture(float2 uv, float upPic)
    {
        float3 chart = CalibChart(uv, upPic);
        if (abs(_Calib * 8.0 - 6.0) < 0.5) chart = WorldFix(chart);
        return chart;
    }

    // ---- What the Lens and Finish passes draw (here, because the Rescue pass does both)
    float4 LensColor(v2fDof i)
    {
        gAFDist = i.zFocus;
        float2 uv = i.grabPos.xy / i.grabPos.w;
        float2 suv = i.screenPos.xy / i.screenPos.w;
        // +1 if the depth texture runs the same way up as the grab texture, -1 if flipped
        float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
        // +1 if the grab's v goes up the screen (pixel rows count down)
        float upSign = (ddy_fine(uv.y) * ddy_fine(i.pos.y) < 0.0) ? 1.0 : -1.0;
        // the same from screen UV, which (unlike pixel rows) holds inside the camera
        float upPic = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
        gMaskFocus = DofFocusDistance(upPic);
        float aspect = _ScreenParams.x / _ScreenParams.y;
        bool isCapture = _VRChatCameraMode > 2.5;
        bool doFx = FxOn();

        float2 halfExt;
        GetFrame(aspect, halfExt);

        if (doFx) gAEGain = AEGain();                      // every SampleGrab below is exposed

        // Lens is normalized to the visible frame (or the full sensor), corners = 1
        float2 lensExt = (_FitLensToFrame > 0.5) ? halfExt : float2(0.5, 0.5);
        float2 c = uv - 0.5;
        float2 p = float2(c.x * aspect, c.y);
        float2 corner = float2(lensExt.x * aspect, lensExt.y);
        float r2 = dot(p, p) / dot(corner, corner);

        // Brown-Conrady style radial model: + = barrel, - = pincushion
        float theta = BarrelTheta();
        float k = DistortK(r2, theta) + _DistortionCubic * r2 * r2;
        float kCorner = DistortK(1.0, theta) + _DistortionCubic;
        float fit = (_AutoFit > 0.5) ? 1.0 / max(kCorner, 1.0) : 1.0;
        float2 d = c * k * fit / _Zoom;

        // Lateral chromatic aberration: per-channel scale, grows toward the edges
        float2 uvG = 0.5 + d;
        float2 uvR = 0.5 + d * (1.0 + _CA);
        float2 uvB = 0.5 + d * (1.0 - _CA);
        if (ShiftActive())
        {
            // Shift: picture-up from screen UV (pixel rows can't tell inside the camera)
            float upV = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
            float kk = ShiftScale(upV);
            uvG = ShiftMap(uvG, upV, kk);
            uvR = ShiftMap(uvR, upV, kk);
            uvB = ShiftMap(uvB, upV, kk);
        }

        float3 col;
        col.r = SampleGrab(uvR).r;
        col.g = SampleGrab(uvG).g;
        col.b = SampleGrab(uvB).b;

        // Black outside the source frame (only visible with Auto Fit off)
        float2 inside = step(0.0, uvG) * step(uvG, 1.0);
        col *= inside.x * inside.y;

        float4 res;
        [branch]
        if (!doFx) res = float4(SampleGrab(uv), 1.0);      // Photo-Only preview (Finish adds metering)
        else if (SSRViewOn())
        {
            // Show Reflections Only: nothing else is added (the meter's bytes stay in alpha)
            bool meterPx = AEReadoutOn() && AEMeterPixel(uv, float2(AE_DATA_W, 0.5));
            res = float4(col, meterPx ? PicTap(uv).a : 1.0);
        }
        else
        {
            bool aoOnly = false;
            float3 aoPic = 0.0;
            // Background Exposure first, like a real exposure change: AO, bloom and the
            // color stage all see the adjusted brightness. City Lights here too, so Depth of
            // Field builds its bokeh from the kept and boosted lights.
            bool backdrop = BackdropActive();                  // then there's no background to work on
            bool bgExp = BgExposureActive() && !backdrop;
            bool cityLights = CityLightsActive() && !backdrop && gPic == 0;
            if (bgExp || cityLights)
            {
                float bgM = BgMask(uvG, depthFlip);
                float bgG = exp2(_BgExposure * bgM);
                if (cityLights && bgM > 0.001) bgG = CityLightGain(col, uv, uvG, upPic, depthFlip, bgM, bgG);
                col *= bgG;
            }

            // Ambient occlusion, looked up where this pixel's color came from (follows the
            // distortion). Needs the depth light; without usable depth it just does nothing.
            if (_AOOn > 0.5 && DepthUsable())
            {
                // The AO pass's result is in the grab's alpha (always <= 0.5). Checked at one
                // fixed spot so every pixel takes the same path.
                bool stored = PicTap(float2(0.5, 0.5)).a < 0.75;
                float vis;
                if (stored)
                    vis = SmoothStoredAO(uvG, depthFlip);                  // full resolution
                else
                    vis = QuadAverage(AOVisibility(uvG, depthFlip, i.pos.xy, false), i.pos.xy);
                float ao = pow(saturate(vis), 1.5 * _AOStrength);

                // Highlight protection: AO only really darkens indirect light, so bright
                // (directly lit) areas keep less of it
                float white = exp2(-_CamExposure);
                float bright = sqrt(saturate(dot(col, float3(0.2126, 0.7152, 0.0722)) / white));
                ao = lerp(ao, 1.0, _AOHighlights * smoothstep(0.35, 0.9, bright));

                // Multi-bounce (Jimenez 2016): light-colored surfaces bounce light back into
                // their own corners, so they darken less (and slightly take on their color).
                // The pixel's color stands in for the surface color.
                float3 alb = saturate(col / white);
                float3 mbA = 2.0404 * alb - 0.3324;
                float3 mbB = -4.7951 * alb + 0.6417;
                float3 mbC = 2.7552 * alb + 0.6903;
                float3 ao3 = max(ao.xxx, ((ao * mbA + mbB) * ao + mbC) * ao);

                bool preview = _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;
                if (_AOView > 0.5 && preview)
                {
                    // Gray = full-resolution AO. Orange tint = the frame had no alpha channel
                    // and the older 2x2-block fallback is in use.
                    aoPic = stored ? ao.xxx : ao * float3(1.0, 0.72, 0.45);
                    aoOnly = true;
                }
                col *= ao3;

                // Color bounce (GTAO Hybrid, RMAO, Cone RMAO): light from nearby surfaces, tinted by this
                // surface's own color
                if (AOUsesThickness() && _AOBounce > 0.001)
                    col += ColorBounce(uvG, depthFlip) * alb * _AOBounce;
            }

            [branch]
            if (aoOnly) res = float4(aoPic, 1.0);
            else
            {
                // The backdrop, before the glow: the subject's bloom spreads over it
                if (backdrop) col = lerp(col, BackdropColor(uv, upPic), BackdropCover(uvG, depthFlip));

                // Single-pass bloom: golden-angle spiral of thresholded taps, gaussian-weighted
                if (_BloomOn > 0.5 && _BloomIntensity > 0.0)
                {
                    float3 bloom = 0;
                    float wsum = 0;
                    const float golden = 2.39996323;
                    [loop]
                    for (int t = 0; t < BLOOM_TAPS; t++)
                    {
                        float f = (t + 0.5) / BLOOM_TAPS;
                        float rad = sqrt(f) * _BloomRadius;
                        float ang = t * golden;
                        // in source space, scaled by the local distortion so the glow keeps
                        // its on-screen size (a strong barrel magnifies the middle a lot)
                        float2 off = float2(cos(ang), sin(ang)) * rad * (k * fit);
                        off.x /= aspect;
                        float w = exp(-4.0 * f);
                        float3 tap = SampleGrab(uvG + off);
                        if (bgExp) tap *= BgGain1(uvG + off, depthFlip);
                        bloom += Prefilter(tap) * w;
                        wsum += w;
                    }
                    col += (bloom / wsum) * _BloomIntensity * _BloomTint.rgb;
                }

                // The bright parts for the flare, in small, in alpha (the AO stored there has been
                // used by now). A texel looks where its own place on the output gets its color
                // from, so the streaks follow the distortion and zoom.
                float flareA = 1.0;
                [branch]
                if (FlareActive() && gPic == 0)
                {
                    int set;
                    FlareMap M = FlareLayout();
                    float2 q = FlareTexel(M, uv, set);
                    flareA = 0.0;
                    [branch]
                    if (set >= 0)
                    {
                        float2 fd = FlareDir(upSign, FlareSetArm(set), FlareArms());
                        float2 at = M.mid + 0.5 + fd * ((q.x - M.ha) * M.fl) + float2(-fd.y, fd.x) * ((q.y - M.hc) * M.fc);
                        float fs;
                        float2 fg = LensSourceUV(at / _ScreenParams.xy, upPic, fs);
                        flareA = FlareEncode(FlareLevel1(M, at, fg, fs / _ScreenParams.xy, fd, FlareSetChan(set)));
                    }
                }
                if (AEReadoutOn() && AEMeterPixel(uv, float2(AE_DATA_W, 0.5)))
                    flareA = PicTap(uv).a;     // keep the meter's bytes
                res = float4(col, flareA);
            }
        }
        return res;
    }

    // The foreground over everything LensFX has drawn so far, in the picture's own colors. Soft edges
    // and shadows mix as in an image editor (on the coded levels, not on the light). The
    // slices hold color x opacity, so nothing of what's behind see-through parts gets in.
    float3 FrontOver(float3 col, float2 uv, float upPic)
    {
        float3 r = col;
        float4 f = BackdropPicture(uv, upPic, FrontSlice());
        float a = saturate((f.a - 0.004) / 0.992);                 // compression may be a level off
        [branch]
        if (a > 0.0)
        {
            float3 own = LightToGamma(saturate(f.rgb / max(f.a, 0.004)));
            r = GammaToLight(lerp(LightToGamma(col * exp2(_CamExposure)), own, a)) * exp2(-_CamExposure);
        }
        return r;
    }

    float3 FinishColor(float3 light, bool flare, v2fDof i, float2 uv, float upSign, float upPic, float depthFlip)
    {
        float aspect = _ScreenParams.x / _ScreenParams.y;
        bool doFx = FxOn();
        float2 halfExt;
        GetFrame(aspect, halfExt);

        float3 col = light;
        bool preview = _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;
        if (!doFx)
        {
            col = ApplyMetering(col, uv);                          // Photo-Only preview
        }
        else if (!SSRViewOn() && !(_AOOn > 0.5 && _AOView > 0.5 && preview && DepthUsable()))   // Show AO / Reflections Only: Lens drew it
        {
            float3 plain = col;
            [branch] if (flare && FlareActive()) col += FlareLight(uv, upSign, i.pos.xy);
            col = ApplyColor(col, uv);
            [branch]
            if (BackdropActive())
            {
                // The backdrop keeps its own colours; a flare over it looks as it does elsewhere
                float sc;
                float cover = BackdropCover(LensSourceUV(uv, upPic, sc), depthFlip);
                float3 over = 0.0;
                [branch] if (flare && FlareActive()) over = max(col - ApplyColor(plain, uv), 0.0);
                col = lerp(col, plain + over, cover);
                [branch] if (FrontPicked()) col = FrontOver(col, uv, upPic);
            }
            col = ApplyVignette(col, uv, halfExt, aspect);
            col = ApplyMetering(col, uv);
        }
        return col;
    }

    // at = the place in the picture, uv = in the frame (the same unless Before / After moves it);
    // before = the untouched half: nothing but the reminders
    float3 FinishOverlays(float3 c, float2 at, float2 uv, bool before, float wmUp, float depthFlip)
    {
        float3 col = c;
        bool doFx = FxOn() && !before;
        if (doFx) col = ApplyAEMap(col, at, wmUp);                 // over the metering overlays
        if (doFx) col = ApplyGuide(col, at);
        col = ApplyPreCapNote(col, uv, wmUp);
        if (doFx) col = WorldFix(col);                             // last: the world's grading comes next
        [branch] if (SideOn()) col = SideMarks(col, uv, wmUp);
        return WMApply(col, uv, wmUp, depthFlip);
    }

    // These two only draw while the unnamed grabs are this frame's (see MarkIn); the color chart always
    v2fDof vertLens(appdata v)
    {
        v2fDof o = vertFocus(v);
        if (!MarkIn(0)) o.pos = float4(0, 0, 0, 0);
        return o;
    }
    v2fDof vertFinish(appdata v)
    {
        v2fDof o = vertFocus(v);
        if (!MarkIn(0) && !CalibOn()) o.pos = float4(0, 0, 0, 0);
        return o;
    }
    // Rescue: only while they aren't, but LensFX's own named grab is
    v2fDof vertRescue(appdata v)
    {
        v2fDof o = vertFocus(v);
        if (MarkIn(0) || !MarkIn(2) || CalibOn()) o.pos = float4(0, 0, 0, 0);
        return o;
    }
    ENDCG

    SubShader
    {
        Tags
        {
            "Queue"="Overlay+500"
            "RenderType"="Overlay"
            "IgnoreProjector"="True"
            "DisableBatching"="True"
            "PreviewType"="Plane"
            "VRCFallback"="Hidden"
        }
        Cull Off
        ZWrite Off
        ZTest Always

        // AE carry (see AECarryPixel): before LensFX's first grab, copy last frame's meter bytes
        // from the named grab _LensFXAEMeter into row 0 (pixels 0-9; pixel 10 = what it found).
        // Every grab after this one carries them to the meter pass.
        Pass
        {
            ColorMask A

            CGPROGRAM
            #pragma vertex vertCarry
            #pragma fragment fragAECarry
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragAECarry (v2f i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                bool mirror = _VRChatMirrorMode > 0.5;
                bool doFx = _PhotoOnly < 0.5 || _VRChatCameraMode > 2.5;
                float2 px = floor(uv * _ScreenParams.xy);
                if ((!doFx && !mirror) || !AECarryPixel(px)) discard;
                uint k = (uint)px.x;
                float a = 0.0;
                uint gw = 0u, gh = 0u;
                _LensFXAEMeter.GetDimensions(gw, gh);
                bool dims = gw >= 16u && gh >= 1u;
                if (k < 10u)
                {
                    if (dims) a = saturate(_LensFXAEMeter.Load(int3(k, 0, 0)).a);
                }
                else
                {
                    float e, st;
                    uint fl, cb, dg;
                    bool ok = AEPrevReading(false, e, st, fl, cb, dg);
                    uint r10 = dims ? (uint)round(saturate(_LensFXAEMeter.Load(int3(10, 0, 0)).a) * 255.0 - 0.25) : 0u;
                    bool relayed = ok && (r10 & 240u) == 176u;          // a mirror view put them there
                    uint b = mirror ? (176u | (ok ? 1u : 0u))
                                    : (160u | (ok ? 1u : 0u) | ((dg & 64u) != 0u ? 2u : 0u) | (relayed ? 4u : 0u));
                    a = ((float)b + 0.25) / 255.0;
                }
                return float4(0, 0, 0, a);
            }
            ENDCG
        }

        // Mark (see MarkIn): three faint pixels that tell LensFX's grabs from another shader's
        Pass
        {
            ColorMask RGB

            CGPROGRAM
            #pragma vertex vertAny
            #pragma fragment fragMark
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragMark (v2f i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                if (!MarkPixel(uv)) discard;
                return float4(MarkColor(uv), 1.0);
            }
            ENDCG
        }

        GrabPass { }

        // Clean: replaces pixels that aren't numbers (see BadRGB) before anything can spread
        // them; every later grab is clean. Color only: alpha holds the auto exposure's bytes.
        Pass
        {
            ColorMask RGB

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragClean
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragClean (v2f i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float3 c = tex2Dlod(_GrabTexture, float4(uv, 0, 0)).rgb;
                if (!BadRGB(c) && !any(c < 0.0)) discard;
                return float4(RawGrab(uv), 1.0);
            }
            ENDCG
        }

        // City Lights' local maxima (Light Spacing): store the brightest of
        // the 8 x 8 around each pixel in alpha (CityMaxEncode), and keep it in the named grab
        // _LensFXCityMax for the Lens pass (the AO pass below reuses alpha). Discarded unless
        // City Lights and Light Spacing are on; the grab runs every frame
        // regardless. Its colour is the picture before LensFX changes anything (Before / After shows it), so
        // this comes before the reflections.
        Pass
        {
            ColorMask A

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragCityMax
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragCityMax (v2f i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                bool doFx = FxOn();
                if (!doFx || !CityLightsActive() || _BgSpacing <= 0.001) discard;
                if (AECarryPixel(floor(uv * _ScreenParams.xy))) discard;      // AE carry bytes
                float2 px = 1.0 / _ScreenParams.xy;
                float m = 0.0;
                [unroll]
                for (int y = -4; y < 4; y++)
                {
                    [unroll]
                    for (int x = -4; x < 4; x++)
                    {
                        float3 c = tex2Dlod(_GrabTexture, float4(saturate(uv + float2(x, y) * px), 0, 0)).rgb;
                        if (!BadRGB(c)) m = max(m, dot(c, float3(0.2126, 0.7152, 0.0722)));
                    }
                }
                return float4(0, 0, 0, CityMaxEncode(m));
            }
            ENDCG
        }

        GrabPass { "_LensFXCityMax" }

        // Screen-space reflections, classic (see SSRShade): colour only, from the grab above.
        // ForwardBase so Unity hands it the reflection probe (Probe Fill); a check in game showed
        // the pass order holds. Skipped while Stochastic is on.
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            ColorMask RGB

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragSSR
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragSSR (v2f i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float upSign = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                if (!SSRActive() || _SSRStoch > 0.5 || MarkPixel(uv)) discard;
                float4 r = SSRShade(uv, floor(uv * _ScreenParams.xy), upSign, depthFlip);
                bool view = SSRViewOn();                                   // reflections on black
                if (r.a <= 0.0 && !view) discard;
                float3 col = view ? float3(0, 0, 0) : RawGrab(uv);
                return float4(lerp(col, r.rgb, r.a), 1.0);
            }
            ENDCG
        }

        // Stochastic reflections, trace (see SSRStochTrace): each pixel's ray distance in alpha
        Pass
        {
            ColorMask A

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragSSRTrace
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragSSRTrace (v2f i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float upSign = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                float2 px = floor(uv * _ScreenParams.xy);
                if (!SSRActive() || _SSRStoch < 0.5 || AECarryPixel(px) || MarkPixel(uv)) discard;
                return float4(0, 0, 0, SSRStochTrace(uv, px, upSign, depthFlip));
            }
            ENDCG
        }

        // Unnamed GrabPass: the picture and the ray distances (runs every frame regardless)
        GrabPass { }

        // Stochastic reflections, resolve (see SSRStochResolve). Writes every pixel, so alpha
        // goes back to 1 and no distances are left for the passes below. Those read the grab
        // above: AO color bounce sees classic reflections but not stochastic ones; the AE meter and
        // Lens (next grab) see both, City Lights' map neither.
        Pass
        {
            Tags { "LightMode"="ForwardBase" }

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragSSRResolve
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragSSRResolve (v2f i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float upSign = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                float2 px = floor(uv * _ScreenParams.xy);
                if (!SSRActive() || _SSRStoch < 0.5 || AECarryPixel(px) || MarkPixel(uv)) discard;
                float4 r = SSRStochResolve(uv, px, upSign, depthFlip);
                float3 col = SSRViewOn() ? float3(0, 0, 0) : tex2Dlod(_GrabTexture, float4(uv, 0, 0)).rgb;
                return float4(lerp(col, r.rgb, r.a), 1.0);
            }
            ENDCG
        }

        // Pass 0 - Ambient occlusion at full resolution. Writes only the frame's alpha channel
        // (visibility * 0.5), which the GrabPass below captures along with the color; the
        // Lens pass smooths it, then reuses alpha for the flare streak (or writes 1). If the
        // camera's frame has no alpha channel the grab reads 1.0 and the Lens pass falls back
        // to the 2x2 method.
        Pass
        {
            ColorMask A

            CGPROGRAM
            #pragma vertex vertAny
            #pragma fragment fragAO
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragAO (v2f i) : SV_Target
            {
                float2 g = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(g.y) >= 0.0) ? 1.0 : -1.0;
                bool doFx = FxOn();
                if (_AOOn < 0.5 || !doFx || !DepthUsable()) discard;
                if (AECarryPixel(floor(g * _ScreenParams.xy))) discard;       // AE carry bytes
                float vis = AOVisibility(g, depthFlip, i.pos.xy, true);
                return float4(0, 0, 0, 0.5 * saturate(vis));
            }
            ENDCG
        }

        // Backdrop cut-out: what the picture will replace turns black, so none of it glows, flares or
        // counts for auto exposure. Along the subject's outline (3 pixels out, 1 in) the subject's own
        // colour is continued instead: those pixels are a mix with the old world, which would
        // show as a thin rim. Color only: alpha holds the AO and the exposure's bytes.
        Pass
        {
            ColorMask RGB

            CGPROGRAM
            #pragma vertex vertFocus
            #pragma fragment fragBackdropCut
            #pragma target 5.0
            #pragma multi_compile_instancing

            float2 BackdropRing(int t)      // whole pixels, so no look mixes two of them
            {
                float a = t * 0.78539816;
                return round(float2(cos(a), sin(a)) * (t < 8 ? 1.0 : 2.7));
            }

            float4 fragBackdropCut (v2fDof i) : SV_Target
            {
                gAFDist = i.zFocus;
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                gMaskFocus = DofFocusDistance((ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0);
                if (!BackdropActive() || MarkPixel(uv)) discard;
                if (!MarkIn(0)) gPic = 1;
                float hidden = BackdropHidesFrom();
                float2 px = 1.0 / _ScreenParams.xy;
                bool mine = SceneEyeDepth(uv, depthFlip) <= hidden;
                float2 dir = 0.0;
                float n = 0.0;
                int t;
                [unroll]
                for (t = 0; t < 16; t++)                                           // the 8 neighbours, then 8 more ~3 pixels out
                {
                    float2 o = BackdropRing(t);
                    if (SceneEyeDepth(uv + o * px, depthFlip) <= hidden) { dir += o; n += 1.0; }
                }
                if (mine && n > 15.5) discard;                                     // well inside the subject
                float3 c = 0.0;
                if (mine || n > 0.5)
                {
                    float len = length(dir);
                    float2 q = uv + (len > 0.01 ? dir / len : float2(0.0, 0.0)) * (mine ? 1.6 : 3.0) * px;
                    c = SampleGrab(q);
                    float far = max(max(SceneEyeDepth(q + float2(px.x, 0.0), depthFlip), SceneEyeDepth(q - float2(px.x, 0.0), depthFlip)),
                                    max(SceneEyeDepth(q + float2(0.0, px.y), depthFlip), SceneEyeDepth(q - float2(0.0, px.y), depthFlip)));
                    [branch]
                    if (len < 0.01 || max(far, SceneEyeDepth(q, depthFlip)) > hidden)
                    {
                        // A strand too thin to have an inside: the darkest of its pixels around here
                        // (a light behind it only ever brightens them), and never enough to glow
                        c = mine ? SampleGrab(uv) : 1e6;
                        [unroll]
                        for (t = 0; t < 16; t++)
                        {
                            float2 g = uv + BackdropRing(t) * px;
                            float3 s = SampleGrab(g);
                            if (SceneEyeDepth(g, depthFlip) <= hidden && Luminance(s) < Luminance(c)) c = s;
                        }
                        c *= min(1.0, 0.7 * exp2(-_CamExposure) / max(Luminance(c), 1e-6));
                    }
                }
                return float4(c, 1.0);
            }
            ENDCG
        }

        // Unnamed GrabPass: the untouched picture (and the AO) for the auto exposure meter
        GrabPass { }

        // Auto exposure meter: 10 pixels of the first row store the exposure in their alpha (see
        // AEExposure); everything else is discarded at once. Bytes: 90, EV high, EV low (EV
        // -10..+10 as 0..65535: the one the game uses), Smoothing (0..1 s as 0..255), stamp
        // high, stamp low (ms, changes every frame), flags (1 = from the last frame's reading,
        // 2 = adjusting, 4 = held by AE Lock), Compensation (-4..+4 EV as 0..255), 0, check
        // (the XOR of bytes 1-8 and 195).
        // In-game smoothing and AE Lock: the carry pass copied the last frame's bytes from the
        // named grab below into row 0 before LensFX's first grab, so the meter eases from that
        // reading toward this one (with
        // hysteresis, AE_START / AE_SETTLE), or keeps it while AE Lock is on.
        Pass
        {
            ColorMask A

            CGPROGRAM
            #pragma vertex vertFocus
            #pragma fragment fragAEMeter
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragAEMeter (v2fDof i) : SV_Target
            {
                gAFDist = i.zFocus;
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                float upSign = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
                gMaskFocus = DofFocusDistance(upSign);
                bool doFx = _PhotoOnly < 0.5 || _VRChatCameraMode > 2.5;
                if (_AEOn < 0.5 || !doFx) discard;
                float2 px = floor(uv * _ScreenParams.xy);
                bool mapPx = px.x >= (float)AEMAP_X0 && px.x < AE_DATA_W && AEMapOn();
                if (px.y > 0.5 || (px.x > 9.5 && !mapPx)) discard;
                if (!MarkIn(0)) gPic = 1;
                uint k = (uint)px.x;
                uint j = mapPx ? k - AEMAP_X0 : 0u;
                // the meter runs once (one call site), for the exposure bytes and the map's zones
                bool need = mapPx || (k != 0u && k != 3u && k != 4u && k != 5u && k != 7u);
                float3 info = float3(0.0, 0.0, 0.0);
                float evMeter = 0.0;
                if (need) evMeter = AEExposure(upSign, depthFlip, mapPx ? j / 3u : 999u, info);
                float evRaw = 0.0, evS = 0.0;
                bool fb = false, adj = false, held = false, relayed = false;
                uint cb = AECompByte();
                uint dg8 = 0u;                       // byte 8: what this pass found in the named grab
                if (need && !mapPx)
                {
                    evRaw = evMeter;
                    evS = evRaw;
                    float prevEv, prevSt;
                    uint prevFl, prevCb;
                    bool locked = _AELock > 0.5 || SSRViewOn();           // the view would meter black
                    // last frame's reading: the copy the carry pass made at the start
                    uint dgC = 0u;
                    bool prevOk = AEPrevReading(true, prevEv, prevSt, prevFl, prevCb, dgC);
                    float gap = AEStamp() - prevSt;
                    gap = (gap < 0.0 ? gap + 65536.0 : gap) * 0.001;          // seconds since it
                    // byte 8 (diagnosis): 1 named grab intact when LensFX started (carry pass),
                    // 2 relayed by a mirror view (a mirror was in the shot: hold), 4 the carried
                    // copy intact (what smoothing uses), 8 smoothing asked for, 16 intact and
                    // under 1 s old, 32 / 128 written by the camera preview / a photo capture,
                    // 64 the named grab is this camera's size
                    uint cp = AEMeterByte(10u);
                    bool carryRan = (cp & 240u) == 160u;
                    relayed = prevOk && carryRan && (cp & 4u) != 0u;
                    dg8 = (carryRan && (cp & 1u) != 0u ? 1u : 0u) | (relayed ? 2u : 0u) | (prevOk ? 4u : 0u)
                        | (dgC & 160u) | (carryRan && (cp & 2u) != 0u ? 64u : 0u);
                    if (_AESmooth > 0.001 || locked) dg8 |= 8u;
                    if (prevOk && gap < 1.0) dg8 |= 16u;
                    if ((_AESmooth > 0.001 || locked) && prevOk)
                    {
                        // a Compensation change applies at once (and keeps working while locked)
                        float base = clamp(prevEv + ((float)cb - (float)prevCb) * (8.0 / 255.0), -10.0, 10.0);
                        if (locked)                                            // AE Lock: hold it
                        {
                            fb = true;
                            held = true;
                            evS = base;
                        }
                        else if (relayed)
                        {
                            // A mirror is in the shot: this frame's result can't reach the next
                            // frame, so the last reading before it is a fixed anchor. Changes
                            // within AE_MIRROR_DZ of it are ignored; bigger ones are followed in
                            // 1/3-stop steps from the anchor.
                            fb = true;
                            float err = evRaw - base;
                            adj = abs(err) > AE_MIRROR_DZ;
                            evS = adj ? base + round(err * 3.0) / 3.0 : base;
                        }
                        else if (gap < 1.0)                                    // else start over
                        {
                            fb = true;
                            float err = evRaw - base;
                            adj = abs(err) > (((prevFl & 2u) != 0u) ? AE_SETTLE : AE_START);
                            float kk = 1.0 - exp(-min(gap, 0.25) / max(_AESmooth, 0.001));
                            evS = adj ? lerp(base, evRaw, kk) : base;          // same frame: kk = 0
                        }
                    }
                }
                uint v = (uint)round(saturate((evS + 10.0) / 20.0) * 65535.0);
                uint sm = (uint)round(saturate(_AESmooth) * 255.0);
                uint st = (uint)AEStamp();
                // flags: 1 smoothed from the last reading, 2 adjusting, 4 held by AE Lock; who wrote
                // it (for the next frame's diagnosis): 8 the camera preview, 16 a photo capture
                bool isPreview = _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;
                uint fl = (fb ? 1u : 0u) | (adj ? 2u : 0u) | (held ? 4u : 0u)
                        | (isPreview ? 8u : 0u) | (_VRChatCameraMode > 2.5 ? 16u : 0u) | (relayed ? 32u : 0u);
                uint hi = v >> 8, lo = v & 255u, sh = st >> 8, sl = st & 255u, rh = cb, rl = dg8;
                uint b = 90u;
                if (k == 1u) b = hi;
                if (k == 2u) b = lo;
                if (k == 3u) b = sm;
                if (k == 4u) b = sh;
                if (k == 5u) b = sl;
                if (k == 6u) b = fl;
                if (k == 7u) b = rh;
                if (k == 8u) b = rl;
                if (k == 9u) b = hi ^ lo ^ sm ^ sh ^ sl ^ fl ^ rh ^ rl ^ 195u;
                float outB = (float)b;
                if (mapPx)                                                     // Show AE Map: zone data
                {
                    uint c3 = j % 3u;
                    outB = c3 == 0u ? round(info.x * 255.0) : (c3 == 1u ? round(info.y * 255.0) : info.z);
                }
                return float4(0, 0, 0, (outB + 0.25) / 255.0);
            }
            ENDCG
        }

        // Named GrabPass: Unity fills it once a frame, for the first view that draws this object,
        // and makes it global: the next frame's meter pass reads the meter's 10 pixels from it
        // before it is grabbed again (it ignores a grab without them, e.g. from your own view).
        GrabPass { "_LensFXAEMeter" }

        // Unnamed GrabPass: grabs fresh for every camera that renders this object
        GrabPass { }

        // ---------------------------------------------------------------- 1. lens
        // Distortion, chromatic aberration, ambient occlusion and bloom, in scene light. With the
        // anamorphic flare on, alpha carries its short pre-blurred streak to the Finish pass.
        Pass
        {
            CGPROGRAM
            #pragma vertex vertLens
            #pragma fragment fragLens
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragLens (v2fDof i) : SV_Target
            {
                float4 c = LensColor(i);
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                if (SideParked(uv, (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0))
                    c.rgb = SideBefore(SideMove(uv, SidePos(uv) < gSideQ ? gSideQ : gSideQ - gSideMid));
                return MarkPixel(uv) ? float4(MarkColor(uv), c.a) : c;     // for the grabs that follow (see MarkIn)
            }
            ENDCG
        }

        // Second unnamed GrabPass: the Lens pass's result (and the flare's bright parts in alpha)
        GrabPass { }

        // ---------------------------------------------------------------- depth of field
        // DoF Prefilter: a small same-side blur of the blurred areas (fills the gaps between the
        // Gather pass's samples). Color only, so the flare streak in alpha is kept.
        Pass
        {
            ColorMask RGB

            CGPROGRAM
            #pragma vertex vertDofPre
            #pragma fragment fragDofPre
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragDofPre (v2fDof i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                // +1 if the grab's v goes UP the picture. Screen UV (suv) always runs up the picture;
                // pixel rows (i.pos.y) don't inside the camera's render texture, so they can't be used
                float upSign = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
                if (!DofActive() || MarkPixel(uv) || SideParked(uv, upSign)) discard;
                gAFDist = i.zFocus;
                DofLens L = DofSetup(uv, upSign);
                float c = DofCoC(L, DofDepth(L.src, depthFlip), 0);
                float ac = abs(c);
                // The gather's sample ellipse (a circle unless explosive bokeh stretch it):
                // blur over about one gap between its samples, in the same ellipse
                float aspect = _ScreenParams.x / _ScreenParams.y;
                float2 p = float2((uv.x - 0.5) * aspect, (uv.y - 0.5) * upSign);
                DofSpread SP = DofSpreadFor(ac, DofFrameRadius(p));
                float r1 = ac * sqrt(3.14159265 / SP.n) * 0.8;            // about one sample gap
                if (r1 * SP.sE < 0.75) discard;                            // sharp enough already
                float2 en = normalize(p + 1e-6);
                float2 eo = float2(en.x, en.y * upSign) * SP.sE;          // along the radius
                float2 no = float2(en.y, -en.x * upSign) * SP.sW;         // across

                int m = DofPreTaps(ac);
                float2 texel = 1.0 / _ScreenParams.xy;
                float3 sum = SampleGrab(uv);
                float wsum = 1.0;
                [loop]
                for (int t = 0; t < m; t++)
                {
                    float rr = sqrt((t + 0.5) / m) * r1;
                    float a = t * 2.39996323;
                    float2 o = (eo * cos(a) + no * sin(a)) * rr;           // output pixels
                    float ct = DofCoC(L, DofDepth(L.src + o * L.scale * texel, depthFlip), o);
                    float ok = (ct * c > 0.0 && abs(ct) >= 0.5 * ac) ? 1.0 : 0.0;
                    if (ok > 0.0)
                    {
                        sum += SampleGrab(uv + o * texel);
                        wsum += 1.0;
                    }
                }
                return float4(sum / wsum, 1.0);
            }
            ENDCG
        }

        // Dehaze's haze map, 1 of 3 (see ApplyDehaze): the picture in small. Alpha of the last rows only.
        Pass
        {
            ColorMask A

            CGPROGRAM
            #pragma vertex vertHazeCells
            #pragma fragment fragHazeCells
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragHazeCells (v2fHaze i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                SideParked(uv, (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0);     // (keeps SampleGrab out of the parked pixels)
                return float4(0, 0, 0, HazeCellsPass(uv));
            }
            ENDCG
        }

        // Fourth unnamed GrabPass: the prefiltered picture
        GrabPass { }

        // DoF Gather: the bokeh itself. Color only (keeps the flare streak in alpha).
        Pass
        {
            ColorMask RGB

            CGPROGRAM
            #pragma vertex vertDofGather
            #pragma fragment fragDofGather
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragDofGather (v2fDof i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                // +1 if the grab's v goes UP the picture. Screen UV (suv) always runs up the picture;
                // pixel rows (i.pos.y) don't inside the camera's render texture, so they can't be used
                float upSign = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
                if (!DofActive() || MarkPixel(uv) || SideParked(uv, upSign)) discard;
                float2 texel = 1.0 / _ScreenParams.xy;

                gAFDist = i.zFocus;
                DofLens L = DofSetup(uv, upSign);
                float zc = DofDepth(L.src, depthFlip);
                float c = DofCoC(L, zc, 0);
                float ac = abs(c);

                // Where this pixel is in the frame (y up, frame heights from the centre): cat's eye
                // and explosive bokeh depend on where each sample is; eo / no = along / across the
                // line from the centre, in output pixels (y as in the grab)
                float aspect = _ScreenParams.x / _ScreenParams.y;
                float2 p = float2((uv.x - 0.5) * aspect, (uv.y - 0.5) * upSign);
                float rn = DofFrameRadius(p);
                float2 en = normalize(p + 1e-6);
                float2 eo = float2(en.x, en.y * upSign);
                float2 no = float2(en.y, -en.x * upSign);
                float invH = 1.0 / _ScreenParams.y;
                DofExpK K = DofExpConsts();

                float R = ac;
                float sP = DofSpreadFor(L.cap, rn).sE;        // explosive foreground reach further
                float dist = L.cap * sP;
                float nearMin = max(1.5 * ac, ac + 2.0);     // a sample this much blurrier and nearer is foreground
                // A blurred foreground nearby can reach over this pixel: 11 rings of 8 probes, each
                // ring 0.6x the last, from the largest blur down to a few pixels, so a foreground
                // is found whatever the size of its blur. A ring is skipped if nothing in the frame
                // is near enough to be found there; the four smallest also if this pixel's own
                // blur is already as large as what they'd add.
                float maxFront = DofMaxFront(L, i.zNear);
                [unroll]
                for (int ring = 0; ring < 11; ring++)
                {
                    [branch]
                    if (maxFront > nearMin && 0.6 * dist <= maxFront * sP && (ring < 7 || dist > nearMin * sP))
                    [unroll]
                    for (int j = 0; j < 8; j++)
                    {
                        float a = j * 0.7853982 + ring * 0.7;
                        float2 o = float2(cos(a), sin(a)) * dist;
                        float cp = DofCoC(L, DofDepth(L.src + o * L.scale * texel, depthFlip), o);
                        if (cp < 0.0 && -cp * sP >= 0.6 * dist) R = max(R, -cp);
                    }
                    dist *= 0.6;
                }
                int share = DofShare(ac, DofSpreadFor(ac, rn).n);
                int mine = DofShareAt(uv, share);
                bool own = ac >= 0.5;
                bool fore = R > nearMin;                     // less than that never counts in step 2

                float3 col = SampleGrab(uv);
                if (own || fore)
                {
                    // 1. This pixel's own blur, from the samples within it (apart from a clearly
                    //    nearer, blurrier foreground, which is step 2).
                    //    Behind the focus: the average of every sample whose bokeh covers it.
                    //    In front of the focus: like a real lens, a blurred object turns see-through
                    //    toward its edges. Its own samples spread their light over their whole bokeh
                    //    (weight 1 / bokeh area), which says how much of this pixel the object
                    //    covers; what's clearly behind it shows through the rest.
                    //    Explosive Tip Glow only weights the color (mg); how much is covered uses
                    //    the plain shape (mc), so glow never makes a foreground see-through.
                    float3 res = col;
                    if (own)
                    {
                        DofSpread SO = DofSpreadFor(ac, rn);
                        int n = (int)((uint)(SO.n + share - 1) / (uint)share);
                        float w0 = min(1.0, n / (3.14159265 * ac * ac * SO.sE * SO.sB * SO.tA));  // this pixel's own share
                        bool front = c < 0.0;
                        float fO = front ? -1.0 : 1.0;
                        float g0, a0;
                        DofShapeDist(float2(0.0, 0.0), p, fO, K, g0, a0);
                        float white = exp2(-_CamExposure);
                        float3 bg = front ? float3(0, 0, 0) : col * (w0 * g0);
                        float bw = front ? 0.0 : w0 * g0;
                        float3 fs = col * (w0 * g0 / (ac * ac));
                        float fsw = w0 * g0 / (ac * ac);
                        float fcov = w0 / (ac * ac * a0);
                        [loop]
                        for (int t = 0; t < n; t++)
                        {
                            float jac;
                            float2 o = DofPetalTap(t, n, mine, share, ac, SO, K, eo, no, fO, jac);   // output pixels
                            float zt = DofDepth(L.src + o * L.scale * texel, depthFlip);
                            float ct = DofCoC(L, zt, o);
                            float reachRaw = abs(ct);
                            float reach = reachRaw;
                            if (zt > zc) reach = min(reach, 2.0 * ac);   // background can't cover the subject
                            if (zt < zc && reach > nearMin) continue;     // foreground: step 2
                            float2 od = float2(o.x, o.y * upSign);       // y up
                            float g, ar;
                            float dd = DofShapeDist(-od / max(reach, 1e-3), p + od * invH, ct < 0.0 ? -1.0 : 1.0, K, g, ar);
                            float mc = saturate((1.0 - dd) * reach + 0.5) * jac;
                            float mg = mc * g;
                            bool behind = front && zt > zc && reachRaw < 0.8 * ac;   // clearly behind this object
                            if (mc <= 0.0 && !behind) continue;                      // doesn't reach this pixel
                            float3 tap = SampleGrab(uv + o * texel);
                            if (!front)
                            {
                                bg += tap * mg;
                                bw += mg;
                            }
                            else if (behind)
                            {
                                // its own bokeh, plus a faint even share of every such sample so
                                // there's always something to see through to (bright lights capped
                                // at white there, so they don't turn into dots)
                                float tl = max(max(tap.r, tap.g), max(tap.b, 1e-6));
                                bg += tap * mg + tap * (min(1.0, white / tl) * 0.05 * jac);
                                bw += mg + 0.05 * jac;
                            }
                            else
                            {
                                float r2 = max(reach * reach, 1e-3);
                                fs += tap * (mg / r2);
                                fsw += mg / r2;
                                fcov += mc / (r2 * ar);
                            }
                        }
                        if (front)
                        {
                            float cover = saturate(fcov * ac * ac * SO.sE * SO.sB * SO.tA / n);
                            float3 fcol = fs / fsw;
                            float3 bcol = bw > 1e-3 ? bg / bw : fcol;
                            res = lerp(bcol, fcol, cover);
                        }
                        else res = bg / bw;
                    }

                    // 2. A blurred foreground spreading over it: each foreground sample's light is
                    //    spread over its whole bokeh, so it covers this pixel by (sample area /
                    //    its bokeh area); the covered share shows the foreground
                    if (fore)
                    {
                        DofSpread SF = DofSpreadFor(R, rn);
                        int nf = max((int)((uint)(min(SF.n, SF.nh) + share - 1) / (uint)share), share > 1 ? 8 : 16);
                        float3 fc = 0;
                        float fw = 0.0;
                        float fwc = 0.0;
                        [loop]
                        for (int t = 0; t < nf; t++)
                        {
                            float jac;
                            float2 o = DofPetalTap(t, nf, mine, share, R, SF, K, eo, no, -1.0, jac);
                            float zt = DofDepth(L.src + o * L.scale * texel, depthFlip);
                            float reach = abs(DofCoC(L, zt, o));
                            if (!(zt < zc && reach > nearMin)) continue;
                            float2 od = float2(o.x, o.y * upSign);
                            float g, ar;
                            float dd = DofShapeDist(-od / max(reach, 1e-3), p + od * invH, -1.0, K, g, ar);
                            float mc = saturate((1.0 - dd) * reach + 0.5) * jac / (reach * reach);
                            if (mc <= 0.0) continue;
                            fc += SampleGrab(uv + o * texel) * (mc * g);
                            fw += mc * g;
                            fwc += mc / ar;
                        }
                        float alpha = saturate(fwc * R * R * SF.sE * SF.sB * SF.tA / nf);
                        if (fw > 0.0) res = lerp(res, fc / fw, alpha);
                    }
                    col = res;
                }
                else discard;

                return float4(col, 1.0);
            }
            ENDCG
        }

        // Dehaze's haze map, 2 of 3: the haze colour, and how the haze follows the brightness
        Pass
        {
            ColorMask A

            CGPROGRAM
            #pragma vertex vertHazeFit
            #pragma fragment fragHazeFit
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragHazeFit (v2fHaze i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                return float4(0, 0, 0, HazeFitPass(uv, i.color));
            }
            ENDCG
        }

        // Fifth unnamed GrabPass: the picture with depth of field
        GrabPass { }

        // DoF Smooth: averages the pixels that shared a big blur's samples (see DofShare).
        // Neighbours that are much sharper are left out, so a subject doesn't bleed into the
        // blur around it. Color only; also draws Show Focus.
        Pass
        {
            ColorMask RGB

            CGPROGRAM
            #pragma vertex vertDofPre
            #pragma fragment fragDofSmooth
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragDofSmooth (v2fDof i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                float upSign = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
                if (!DofActive() || MarkPixel(uv) || SideParked(uv, upSign)) discard;
                bool preview = _VRChatCameraMode > 0.5 && _VRChatCameraMode < 2.5;
                bool showFocus = _DofView > 0.5 && preview;
                float2 texel = 1.0 / _ScreenParams.xy;
                gAFDist = i.zFocus;
                DofLens L = DofSetup(uv, upSign);
                float zs = DofDepth(L.src, depthFlip);
                float ac = abs(DofCoC(L, zs, 0));
                float aspect = _ScreenParams.x / _ScreenParams.y;
                float2 p = float2((uv.x - 0.5) * aspect, (uv.y - 0.5) * upSign);
                int share = DofShare(ac, DofSpreadFor(ac, DofFrameRadius(p)).n);
                if (share == 1 && !showFocus) discard;

                float3 col = SampleGrab(uv);
                [branch]
                if (share > 1)
                {
                    // 16: the 4 x 4 pixels around this one. 4: 3 x 3 with half weight at the
                    // sides. Either way each share counts the same.
                    uint m = share == 16 ? 4u : 3u;
                    float3 sum = 0;
                    float wsum = 0.0;
                    [loop]
                    for (uint t = 0u; t < m * m; t++)
                    {
                        float2 o = float2(t % m, t / m) - 1.0;
                        float w = share == 16 ? 1.0 : (2.0 - abs(o.x)) * (2.0 - abs(o.y));
                        float cn = abs(DofCoC(L, DofDepth(L.src + o * L.scale * texel, depthFlip), o));
                        if (cn < 0.5 * ac) continue;
                        sum += SampleGrab(uv + o * texel) * w;
                        wsum += w;
                    }
                    if (wsum > 0.0) col = sum / wsum;
                }

                if (showFocus)
                {
                    // Show Focus (preview only): green where it's sharp (under 1 pixel of blur),
                    // plus a small square at the autofocus point (Area Autofocus: its circle)
                    float sharp = zs > L.back ? 0.0 : 1.0 - smoothstep(0.5, 1.5, ac);         // (not the backdrop)
                    col = lerp(col, float3(0.1, 1.0, 0.2) * max(Luminance(col), 0.25), 0.55 * sharp);
                    if (_DofAF > 0.5)
                    {
                        float2 af = float2(saturate(_DofAFX), saturate(_DofAFY));
                        af.y = upSign > 0.0 ? 1.0 - af.y : af.y;
                        float2 dpx = abs(uv - af) * _ScreenParams.xy;
                        float h = 0.02 * _ScreenParams.y;
                        float edge = max(dpx.x, dpx.y);
                        if (_DofAFArea > 0.5)
                        {
                            h = DofAFRadius() * _ScreenParams.y;
                            edge = length(dpx);
                        }
                        if (edge < h && edge > h - max(1.0, 0.002 * _ScreenParams.y)) col = float3(1.0, 1.0, 1.0) * exp2(-_CamExposure);
                    }
                }
                return float4(col, 1.0);
            }
            ENDCG
        }

        // ---------------------------------------------------------------- flare streak
        // Draws the bright parts out into long streaks, in the small tiles in alpha (see
        // FlareLayout). Nothing to do anywhere else.
        Pass
        {
            ColorMask A

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragFlareAcross
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragFlareAcross (v2f i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                bool doFx = FxOn();
                if (!doFx || !FlareActive()) discard;
                if (tex2Dlod(_GrabTexture, float4(0.5, 0.5, 0, 0)).a >= 0.75) discard;   // no alpha
                if (AEReadoutOn() && AEMeterPixel(uv, float2(AE_DATA_W, 0.5))) discard;       // auto exposure data
                int set;
                FlareMap M = FlareLayout();
                float2 q = FlareTexel(M, uv, set);
                if (set < 0) discard;
                return float4(0, 0, 0, FlareEncode(FlareStreak(M, q, set)));
            }
            ENDCG
        }

        // Dehaze's haze map, 3 of 3: smoothed
        Pass
        {
            ColorMask A

            CGPROGRAM
            #pragma vertex vertHazeSmooth
            #pragma fragment fragHazeSmooth
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragHazeSmooth (v2fHaze i) : SV_Target
            {
                float2 uv = i.grabPos.xy / i.grabPos.w;
                return float4(0, 0, 0, HazeSmoothPass(uv));
            }
            ENDCG
        }

        // Sixth unnamed GrabPass: the same picture with the small streaks in alpha
        GrabPass { }

        // ---------------------------------------------------------------- 2. finish
        // Anamorphic flare, then color, vignette and metering on the Lens pass's result
        Pass
        {
            CGPROGRAM
            #pragma vertex vertFinish
            #pragma fragment fragFinish
            #pragma target 5.0
            #pragma multi_compile_instancing

            // HDR Photo: the scene's light (flare included; no color, vignette or metering), packed
            float3 HDRPhoto(float2 uv, float upSign, float upPic)
            {
                float2 res = _ScreenParams.xy;
                float2 px = floor(float2(uv.x, upPic > 0.0 ? 1.0 - uv.y : uv.y) * res);     // from the top left
                float2 tile = floor(res * 0.5);
                float2 at = 2.0 * (px - tile * floor(px / tile));
                float3 light = 0;
                [loop]
                for (int k = 0; k < 4; k++)
                {
                    float2 g = (at + float2(k & 1, k >> 1) + 0.5) / res;
                    if (upPic > 0.0) g.y = 1.0 - g.y;
                    light += 0.25 * SampleGrab(g);
                }
                // The flare is smooth: once for the four pixels, and
                // not for the plain picture, which is only there to recognise the photo by
                bool plain = px.x < tile.x && px.y < tile.y;
                [branch]
                if (FlareActive() && !plain)
                {
                    float2 m = (at + 1.0) / res;
                    if (upPic > 0.0) m.y = 1.0 - m.y;
                    light += FlareLight(m, upSign, floor(m * res) + 0.5);
                }
                [branch]
                if (BackdropActive() && FrontPicked())
                {
                    float2 m = (at + 1.0) / res;
                    if (upPic > 0.0) m.y = 1.0 - m.y;
                    light = FrontOver(light, m, upPic);
                }
                return HDRPack(px, tile, light * exp2(_CamExposure));
            }

            float4 fragFinish (v2fDof i) : SV_Target
            {
                gAFDist = i.zFocus;
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float upSign = (ddy_fine(uv.y) * ddy_fine(i.pos.y) < 0.0) ? 1.0 : -1.0;
                float wmUp = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;          // as the readout counts rows
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                gMaskFocus = DofFocusDistance(wmUp);
                float3 col = 0;
                if (CalibOn()) return float4(CalibPicture(uv, wmUp), 1.0);
                float2 at = uv;
                bool before = false;
                [branch]
                if (SideOn())
                {
                    SideParked(uv, wmUp);                          // (keeps SampleGrab out of the parked pixels)
                    float t = SidePos(uv);
                    before = t >= gSideMid;
                    float by = !before ? gSideQ : gSideNamed ? gSideQ - gSideMid : t < gSideMid + gSideQ ? -gSideMid : 0.0;
                    at = SideMove(uv, by);
                    i.pos.xy += (at - uv) * _ScreenParams.xy * float2(1.0, -upSign);
                }
                [branch]
                if (HDRPhotoOn()) col = HDRPhoto(uv, upSign, wmUp);
                else if (before) col = PicFrom(gSideNamed ? 1 : 0, PastMarks(at)).rgb;
                else col = FinishColor(SampleGrab(at), true, i, at, upSign, wmUp, depthFlip);
                if (HDRPhotoOn()) return float4(col, 1.0);
                return float4(FinishOverlays(col, at, uv, before, wmUp, depthFlip), 1.0);
            }
            ENDCG
        }

        // Rescue (see MarkIn): another shader's grab took the place of LensFX's. Lens and Finish in one,
        // from the named grab. Not drawn at all otherwise.
        Pass
        {
            CGPROGRAM
            #pragma vertex vertRescue
            #pragma fragment fragRescue
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragRescue (v2fDof i) : SV_Target
            {
                gPic = 2;
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suv = i.screenPos.xy / i.screenPos.w;
                float upSign = (ddy_fine(uv.y) * ddy_fine(i.pos.y) < 0.0) ? 1.0 : -1.0;
                float wmUp = (ddy_fine(uv.y) * ddy_fine(suv.y) > 0.0) ? 1.0 : -1.0;
                float depthFlip = (ddy_fine(suv.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                float2 at = uv;
                bool before = false;
                [branch]
                if (SideOn())
                {
                    // Every pixel moves by the same, also the ones that then show the untouched half
                    // (LensColor compares neighbours to see which way is up)
                    SideInit(wmUp);
                    before = SidePos(uv) >= gSideMid;
                    at = SideMove(uv, gSideQ);
                    i.pos.xy += (at - uv) * _ScreenParams.xy * float2(1.0, -upSign);
                    i.grabPos.xy += (at - uv) * i.grabPos.w;
                    i.screenPos.xy += (at - uv) * float2(1.0, depthFlip) * i.screenPos.w;
                }
                float3 col = LensColor(i).rgb;
                gAEGain = 1.0;
                [branch]
                if (before) col = SideBefore(SideMove(uv, gSideQ - gSideMid));
                else col = FinishColor(col, false, i, at, upSign, wmUp, depthFlip);
                return float4(FinishOverlays(col, at, uv, before, wmUp, depthFlip), 1.0);
            }
            ENDCG
        }

        // ---------------------------------------------------------------- 3. bars
        // With the Background Mask and Pop-Out Over Bars (GTA) on (and a usable depth texture),
        // anything closer than the Background Distance is left uncovered.
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha

            CGPROGRAM
            #pragma vertex vertFocus
            #pragma fragment fragBars
            #pragma target 5.0
            #pragma multi_compile_instancing

            float4 fragBars (v2fDof i) : SV_Target
            {
                gAFDist = i.zFocus;
                float2 uv = i.grabPos.xy / i.grabPos.w;
                float2 suvw = i.screenPos.xy / i.screenPos.w;
                float wmUp = (ddy_fine(uv.y) * ddy_fine(suvw.y) > 0.0) ? 1.0 : -1.0;
                float depthFlip = (ddy_fine(suvw.y) * ddy_fine(uv.y) >= 0.0) ? 1.0 : -1.0;
                float2 at = uv;
                bool side = SideOn(), before = false;
                [branch]
                if (side)
                {
                    side = MarkIn(0) || MarkIn(2);                 // (neither: the picture is as VRChat drew it, see MarkIn)
                    SideInit(wmUp);
                    before = side && SidePos(uv) >= gSideMid;      // no bars on the untouched half
                    if (side) at = SideMove(uv, gSideQ);
                }
                float a = before ? 0.0 : BarAlpha(at);
                if (a <= 0.0 || HDRPhotoOn() || CalibOn()) discard;       // HDR Photo and the color chart: the whole frame

                if (PopActive() && _PopOverBars > 0.5 && !FrontPicked())
                {
                    gMaskFocus = DofFocusDistance(wmUp);
                    float2 suv = suvw + (at - uv) * float2(1.0, depthFlip);
                    float eye = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(suv, 0, 0)));
                    if (eye < PopDistanceMeters()) discard;   // near: pops out over the bar
                }
                // White Letterboxing: what the camera shows as white at its current Exposure
                float3 bar = WorldFix(_BarWhite > 0.5 ? exp2(-_CamExposure).xxx : _BarColor.rgb);
                [branch] if (side) bar = SideMarks(bar, uv, wmUp);
                return float4(WMApply(bar, uv, wmUp, depthFlip), a);   // the readout watermark goes over the bars too
            }
            ENDCG
        }
    }
    FallBack Off
}
