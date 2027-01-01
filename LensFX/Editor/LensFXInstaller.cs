// LensFX one-click installer for VRChat avatars.
//
// Install:   right-click your avatar in the Hierarchy > LensFX > Install on This Avatar
//            (or select it and use Tools > LensFX > Install on Selected Avatar)
// Uninstall: same menus > Remove from This Avatar
//
// Install creates / updates everything; running it again is safe:
//   - "LensFX Build N - date - fingerprint" (empty, inactive, EditorOnly) under the LensFX object:
//     which package is installed. The same id is in LensFX Controller's window title.
//   - "LensFX" object under the Head bone: Skinned Mesh Renderer, built-in Quad, huge bounds,
//     turned OFF in the scene (so it's off for everyone else)
//   - LensFX_Mat material (shared) using LensFX/CameraOnlyLensFX
//   - "LensFX Gray Card" at the avatar's head: the card for the app's Gray Card white balance
//   - "LensFX Focus Light" under the avatar: a white spotlight for the app's Auto WB at Focus. Off
//     for everyone else like the LensFX object, and dark except while the app measures. Constraints
//     tie it to the world (LensFX_World.prefab), so the app can put it in front of what's in focus
//   - FX layer "LensFX Local": turns the object on only for you (IsLocal)
//   - FX layer "LensFX Controls": one Direct blend tree; each float parameter drives one
//     material value
//   - FX layer "LensFX Reset": reset buttons put sliders back to defaults (Parameter Driver)
//   - Hide My Avatar: a switch in the same blend tree. Every upload fills in the finished avatar's
//     meshes (LensFXHideAtUpload, at the end of this file)
//   - Expression parameters "LensFX/..." (local only = 0 synced bits, saved; LensFX/Bypass
//     isn't saved, nor is LensFX/AELock)
//   - Action Menu: LensFX
//                    ├─ Aspect Ratio  32:9, 2.39:1, 2:1, 16:9 (default), 3:2, 4:3, 5:4, 1:1
//                    ├─ Lens          Distortion, Mustache, Chromatic Aberration,
//                    │                Reset Distortion, Reset Chromatic Aberration,
//                    │                Focus & Bokeh ▸ (Depth of Field, Autofocus, Focus Distance,
//                    │                Aperture, AF Point ▸ (AF Point X, AF Point Y, Area
//                    │                Radius, Area Autofocus), Bokeh ▸
//                    │                (Bokeh Shape ▸ (Round, 4-9 Blades, More Shapes ▸ (Heart, Star,
//                    │                Donut, Paw Print, Fish)), Shape Rotation, Blade Roundness,
//                    │                Cat's Eye, Oval, Quality ▸ (Quality,
//                    │                Extended Quality (to 64x)), Reset Bokeh, Explosive Bokeh ▸ (Explosive
//                    │                Bokeh, Stretch, Tip Sharpness, Tip Glow, Reset Explosive)), Show Focus, Tilt-Shift ▸ (Tilt-Shift, Focus Tilt,
//                    │                Tilt Direction, Vertical Shift, Horizontal Shift, Reset Tilt-Shift))
//                    ├─ Bloom & Flare Bloom, Intensity, Threshold, Radius, Reset Bloom,
//                    │                Anamorphic Flare ▸ (Anamorphic Flare, Intensity, Threshold,
//                    │                Length, Shape ▸ (Anamorphic Streak / 4-Point Star /
//                    │                6-Point Star, Angle, Falloff, Thickness), Flare Color ▸ (Hue, Color
//                    │                Strength, color presets), Neutral Color, Reset Flare)
//                    ├─ Color         Contrast, Saturation, Dehaze, Vibrance,
//                    │                Tone ▸ (Highlights, Shadows, Whites, Blacks, Reset Tone),
//                    │                White Balance ▸ (Temperature, Tint, 3200 K ... 9000 K presets),
//                    │                Auto Exposure ▸ (Auto Exposure, Compensation, Smoothing, AE Lock,
//                    │                Metering ▸ (Scene / Subject / Focus Highlights / Depth Matrix),
//                    │                Depth Matrix ▸ (Meter Subject ▸ (Auto / Follow Focus / AF Point /
//                    │                Nearest Subject / Whole Frame), Preserve Scene Brightness,
//                    │                Highlight Priority, Show AE Map), Limits ▸ (Lowest Correction, Highest
//                    │                Correction, Highlight Limit), Reset Auto Exposure), Reset Color
//                    ├─ Vignette      Amount, Midpoint, Roundness, Feather, Highlights,
//                    │                Style ▸ Highlight Priority / Color Priority / Paint Overlay
//                    ├─ AO & Reflections  Ambient Occlusion, Strength, Radius, Highlight Protection,
//                    │                     Method ▸ (GTAO / GTAO Hybrid / RMAO / Cone RMAO / MSVO /
//                    │                     Scalable AO / SSAO), Settings ▸ (Quality, Extended
//                    │                     Quality, Smoothing, Thickness, Color Bounce, Show AO Only),
//                    │                     Screen Space Reflections ▸ (Reflections, Strength, Roughness, Floor
//                    │                     Only, Use Stochastic SSR, Probe Fill, Settings ▸ (Quality, Max
//                    │                     Distance, 16 / 64 / 256 Shared Rays, Show Reflections Only), Reset Reflections), Reset AO
//                    ├─ Background Mask  Background Mask, Distance ▸ (Background Distance, Follow
//                    │                Autofocus, Distance Behind Subject), Background Exposure,
//                    │                Pop-Out Over Bars (GTA), Highlight Recovery ▸ (Highlight Recovery,
//                    │                Keep Highlights, Light Spacing, Light Boost), Bar Tilt ▸ (Bar
//                    │                Tilt, White Letterboxing, Tilt Wobble, Wobble Speed), Reset Background Mask,
//                    │                Backdrop ▸ (Backdrop, Picture ▸ (your pictures), Distance ▸, Blur With
//                    │                Depth of Field, Hide My Avatar)
//                    └─ Metering      ARRI False Color, Rainbow False Color, Highlight Zebras,
//                                     Highlight Level, Shadow Zebras, Shadow Level,
//                                     Exposure Match, Before / After ▸ (Before / After, Divider Line, Labels)
//   - Backdrop pictures: every picture in Assets/LensFX Backdrops is packed into
//     LensFX_Backdrops.asset (1920 x 1080 each) for the material. Your files aren't changed.
//   - Depth: a tiny directional "depth light" under the LensFX object switches on while
//     Background Mask, Backdrop, Ambient Occlusion, Depth of Field, Reflections or Subject auto exposure is on. Stencil settings left on Poiyomi materials by the old
//     "Avatars Over Bars" option are restored on Install and Remove.
// If the avatar has no custom FX controller, Expression Parameters or Expressions Menu,
// new ones are created for it.

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using UnityEngine.Rendering;
using VRC.SDK3.Avatars.Components;
using VRC.SDK3.Avatars.ScriptableObjects;
using VRC.Dynamics;
using VRC.SDK3.Dynamics.Constraint.Components;
using VRC.SDKBase;
using VRC.SDKBase.Editor.BuildPipeline;

namespace LensFXTools
{
    public static class LensFXInstaller
    {
        const string ShaderGuid = "bcea601fd35d4780b50eea9b384f762c";
        const string ShaderName = "LensFX/CameraOnlyLensFX";
        const string CardShaderGuid = "c7f3a1d94be84e6f9a5d20b7e8461c3d";
        const string CardShaderName = "LensFX/GrayCard";
        const string CardMaterialPath = "Assets/LensFX/LensFX_GrayCard.mat";
        const string CardName = "LensFX Gray Card";

        const string ObjectName = "LensFX";
        // Stamped by tools/build.py ("Build N - date - fingerprint"); the same id is in the
        // shader's first header, README.txt and LensFX Controller's window title.
        const string BuildId = "Build 196 - 2027-01-01 - fa15c9";
        // The Action Menu entry: "LensFX - 61" (short: longer labels get cut off) (the number from BuildId)
        static string MenuLabel => BuildId.StartsWith("Build ", StringComparison.Ordinal)
            ? "LensFX - " + BuildId.Split(' ')[1] : "LensFX - " + BuildId;
        const string RootFolder = "Assets/LensFX";
        const string GeneratedFolder = RootFolder + "/Generated";
        const string MaterialPath = RootFolder + "/LensFX_Mat.mat";
        // The old auto exposure memory (a Custom Render Texture, replaced by smoothing inside the
        // shader): Install deletes these if an older package left them
        const string OldAEMemoryShaderGuid = "0ff2a73c9f164cfe9d73f10a125fa884";
        static readonly string[] OldAEMemoryPaths =
        {
            RootFolder + "/LensFX_AEMemory.asset",
            RootFolder + "/LensFX_AEMemory_Mat.mat",
            RootFolder + "/Shaders/LensFXAEMemory.shader",
        };

        const string ParamPrefix = "LensFX/";
        const string LayerPrefix = "LensFX ";
        const string AspectParam = "LensFX/Aspect";
        const string StyleParam = "LensFX/VignetteStyle";
        const string OneParam = "LensFX/One";          // constant 1, weights the Direct blend tree
        const string LocalParam = "IsLocal";
        // Hide My Avatar: the checkbox, and what LensFX Controller says about the camera (0 = no app,
        // 0.25 = closed, above 0.5 = open)
        const string HideParam = "LensFX/HideMe";
        const string HideAppParam = "LensFX/HideApp";
        const string LocalLayer = "LensFX Local";
        const string ControlsLayer = "LensFX Controls";

        // Must match the shader: value 0 = ZeroAspect (default), then MaxAspect -> 1:1 in log space
        const float OffZone = 0.02f;
        const float MaxAspect = 32f / 9f;  // widest preset; must be >= every preset below
        const float ZeroAspect = 16f / 9f; // VRChat camera's native ratio (parameter value 0)

        // Aspect preset toggles (max 8). The preset matching ZeroAspect uses value 0 (the default).
        static readonly (string label, float aspect)[] Presets =
        {
            ("32:9 Super Ultrawide", 32f / 9f),
            ("2.39:1 CinemaScope", 2.39f),
            ("2:1 Panoramic", 2.0f),
            ("16:9 HD (Default)", 16f / 9f),
            ("3:2 Full Frame", 3f / 2f),
            ("4:3 Classic", 4f / 3f),
            ("5:4 Medium Format", 5f / 4f),
            ("1:1 Square", 1.0f),
        };

        // Vignette style toggles: parameter value -> _VigStyle 0 / 1 / 2 (shader rounds it)
        static readonly (string label, float value)[] VignetteStyles =
        {
            ("Highlight Priority", 0f),
            ("Color Priority", 0.5f),
            ("Paint Overlay", 1f),
        };

        // A float parameter (0..1) driving one material property linearly from min to max.
        // menu = which submenu gets a radial slider for it (null = no slider).
        struct Driven
        {
            public string menu, label, param, prop;
            public float min, max, def;
            public Driven(string menu, string label, string param, string prop, float min, float max, float def)
            {
                this.menu = menu; this.label = label; this.param = param; this.prop = prop;
                this.min = min; this.max = max; this.def = def;
            }
            public float DefaultDial => Mathf.Clamp01((def - min) / (max - min));
        }

        // Parameter names of the older sliders are unchanged, so saved values carry over.
        static readonly Driven[] ControlProps =
        {
            new Driven(null,       "Aspect",               AspectParam,                  "_AspectSelect",    0f,    1f,    0f),

            // -1 pincushion (as strong as before) .. 0 none .. +1 fisheye-strength barrel (shader curve)
            new Driven("Lens",     "Distortion",           "LensFX/Distortion",          "_Distortion",     -1f,    1f,    0f),
            new Driven("Lens",     "Mustache",             "LensFX/Mustache",            "_DistortionCubic",-0.5f,  0.5f,  0f),
            new Driven("Lens",     "Chromatic Aberration", "LensFX/ChromaticAberration", "_CA",              0f,    0.02f, 0f),

            new Driven(null,       "Bloom",                BloomParam,                   "_BloomOn",         0f,    1f,    0f),
            new Driven("Bloom",    "Intensity",            "LensFX/BloomIntensity",      "_BloomIntensity",  0f,    2f,    0.4f),
            new Driven("Bloom",    "Threshold",            "LensFX/BloomThreshold",      "_BloomThreshold",  0f,    2f,    0.85f),
            new Driven("Bloom",    "Radius",               "LensFX/BloomRadius",         "_BloomRadius",     0.005f,0.1f,  0.03f),

            new Driven(null,       "Anamorphic Flare",     FlareParam,                   "_FlareOn",         0f,    1f,    0f),
            // dial; the shader cubes it (79.37% = brightness 0.5) so the low end is fine-grained
            new Driven("Flare",    "Intensity",            "LensFX/FlareIntensity",      "_FlareIntensity01",0f,    1f,    0.32711f),
            new Driven("Flare",    "Threshold",            "LensFX/FlareThreshold",      "_FlareThreshold01",0f,    1f,    1f),
            new Driven("Flare",    "Length",               "LensFX/FlareLength",         "_FlareLength01",   0f,    1f,    0.60466f),
            new Driven("Flare Shape", "Angle",             "LensFX/FlareAngle",          "_FlareAngle01",    0f,    1f,    0.5f),
            new Driven("Flare Shape", "Falloff",           "LensFX/FlareFalloff",        "_FlareFalloff01",  0f,    1f,    0.5f),
            new Driven("Flare Shape", "Thickness",         "LensFX/FlareThickness",      "_FlareThickness01",0f,    1f,    1f),
            // on: streaks take each light's own color, Hue and Color Strength do nothing
            new Driven(null,       "Neutral Color",        FlareNeutralParam,            "_FlareNeutral",    0f,    1f,    0f),
            new Driven(null,       "Flare Shape",          FlareShapeParam,              "_FlareShape",      0f,    2f,    0f),
            new Driven("Flare Color", "Hue",               FlareHueParam,                "_FlareHue",        0f,    1f,    0.6f),
            new Driven("Flare Color", "Color Strength",    FlareSatParam,                "_FlareSat",        0f,    1f,    0.7f),

            new Driven("Vignette", "Amount",               "LensFX/VignetteAmount",      "_VigAmount",      -1f,    1f,    0f),
            new Driven("Vignette", "Midpoint",             "LensFX/VignetteMidpoint",    "_VigMidpoint",     0f,    1f,    0.5f),
            new Driven("Vignette", "Roundness",            "LensFX/VignetteRoundness",   "_VigRoundness",   -1f,    1f,    0f),
            new Driven("Vignette", "Feather",              "LensFX/VignetteFeather",     "_VigFeather",      0f,    1f,    0.5f),
            new Driven("Vignette", "Highlights",           "LensFX/VignetteHighlights",  "_VigHighlights",   0f,    1f,    0f),

            new Driven(null,       "Vignette Style",       StyleParam,                   "_VigStyle",        0f,    2f,    0f),

            // Background Mask: the depth split everything below uses (and the depth light)
            new Driven(null,       "Background Mask",      PopDepthParam,                "_PopDepthOn",      0f,    1f,    0f),
            // dial 0..1 -> 0.25 m .. 10 m on a log scale in the shader; 0.5637 = 2 m
            new Driven("Mask Distance", "Background Distance", "LensFX/PopDistance",     "_PopDistance01",   0f,    1f,    0.5637f),
            // on: the split is this far behind whatever is in focus instead (0.05 m .. 5 m, log; 0.5 = 0.5 m)
            // Backdrop: a picture instead of the background (same split). Picture dial = number / 31
            new Driven(null,       "Backdrop",             BackdropParam,                "_BackdropOn",      0f,    1f,    0f),
            new Driven(null,       "Backdrop Picture",     BackdropImageParam,           "_BackdropIndex",   0f,    MaxBackdrops - 1f, 0f),
            new Driven(null,       "Backdrop Blur",        BackdropBlurParam,            "_BackdropBlur",    0f,    1f,    0f),
            new Driven(null,       "Follow Autofocus",     PopFollowParam,               "_PopFollow",       0f,    1f,    0f),
            new Driven("Mask Distance", "Distance Behind Subject", "LensFX/PopBehind",   "_PopBehind01",     0f,    1f,    0.5f),
            // closer than the Background Distance = drawn over the letterbox bars
            new Driven(null,       "Pop-Out Over Bars (GTA)",    PopOutParam,                  "_PopOverBars",     0f,    1f,    1f),
            // EV for everything beyond the Background Distance
            new Driven("Background Mask", "Background Exposure", "LensFX/BgExposure",    "_BgExposure",     -4f,    4f,    0f),
            // Highlight Recovery (background only): Keep Highlights = threshold white x
            // 2^(-6 x dial); Light Spacing 0 = keep every light, 100% = only the brightest within
            // ~1.6 bokeh widths; Light Boost: dial 0..1 -> x1..x32 log in the shader (0.117 = x1.5)
            new Driven(null,       "Highlight Recovery",   HiRecParam,                   "_BgHiRec",         0f,    1f,    0f),
            new Driven("Highlight Recovery", "Keep Highlights", "LensFX/BgKeepHi",       "_BgKeepHi",        0f,    1f,   0.1f),
            new Driven("Highlight Recovery", "Light Spacing",   "LensFX/BgSpacing",      "_BgSpacing",       0f,    1f,   0.5f),
            new Driven("Highlight Recovery", "Light Boost",     "LensFX/BgBoost",        "_BgBoost01",       0f,    1f,   0.11699f),
            // dial 0..1 -> -45..+45 degrees, 50% = level
            new Driven("Bar Tilt", "Bar Tilt",             "LensFX/BarTilt",             "_BarTilt",       -45f,   45f,    0f),
            new Driven(null,       "White Letterboxing",   BarWhiteParam,                "_BarWhite",        0f,    1f,    0f),
            new Driven(null,       "Tilt Wobble",          WobbleParam,                  "_BarWobble",       0f,    1f,    0f),
            new Driven("Bar Tilt", "Wobble Speed",         "LensFX/BarWobbleSpeed",      "_BarWobbleSpeed01",0f,    1f,    0.5f),

            // Before / After: the middle of the picture twice, with LensFX and without. The switch isn't saved
            new Driven(null,       "Before / After",       SideParam,                    "_SideBySide",      0f,    1f,    0f),
            new Driven(null,       "Divider Line",         SideLineParam,                "_SideLine",        0f,    1f,    1f),
            new Driven(null,       "Labels",               SideLabelsParam,              "_SideLabels",      0f,    1f,    1f),

            // Metering (preview only). False color: 0 off, 0.5 ARRI, 1 Rainbow -> _FalseColor 0 / 1 / 2
            new Driven(null,       "False Color",          FalseColorParam,              "_FalseColor",      0f,    2f,    0f),
            new Driven(null,       "Highlight Zebras",     ZebraHighParam,               "_ZebraHigh",       0f,    1f,    0f),
            new Driven(null,       "Shadow Zebras",        ZebraLowParam,                "_ZebraLow",        0f,    1f,    0f),
            // Calibrate World: the chart the app has shown, and the strength of its correction (not saved)
            new Driven(null,       "Color Chart",          CalibParam,                   "_Calib",           0f,    1f,    0f),
            new Driven(null,       "Focus Light",          FocusLevelParam,              "_FLLevel",         0f,    1f,    0f),
            new Driven(null,       "Focus Light Aim X",    FocusPlacePrefix + "0",       "_FL0",            -FocusLightSpan, FocusLightSpan, 0f),
            new Driven(null,       "Focus Light Aim Y",    FocusPlacePrefix + "1",       "_FL1",            -FocusLightSpan, FocusLightSpan, 0f),
            new Driven(null,       "Focus Light Aim Z",    FocusPlacePrefix + "2",       "_FL2",            -FocusLightSpan, FocusLightSpan, 0f),
            new Driven(null,       "Focus Light X",        FocusPlacePrefix + "3",       "_FL3",            -FocusLightSpan, FocusLightSpan, 0f),
            new Driven(null,       "Focus Light Y",        FocusPlacePrefix + "4",       "_FL4",            -FocusLightSpan, FocusLightSpan, 0f),
            new Driven(null,       "Focus Light Z",        FocusPlacePrefix + "5",       "_FL5",            -FocusLightSpan, FocusLightSpan, 0f),
            new Driven(null,       "World Correction",     WorldFixParam,                "_WorldFix",        0f,    1f,    0f),
            // HDR Photo: photos packed for a DNG, switched by the app, which unpacks them (no menu control, not saved)
            new Driven(null,       "HDR Photo",            HDRPhotoParam,                "_HDRPhoto",        0f,    1f,    0f),
            // "PRECAPTURE ON" / "HDR ON" reminders, flashed by the app when the camera opens (no menu control, not saved)
            new Driven(null,       "Pre-Capture Sign",     PreCapNoteParam,              "_PreCapNote",      0f,    1f,    0f),
            // Framing guide: the distortion that waits for the app's Left Alt hotkey (no menu control, not saved)
            new Driven(null,       "Guide Distortion",     GuidePrefix + "Distortion",   "_GuideDistortion", -1f,   1f,    0f),
            new Driven(null,       "Guide Mustache",       GuidePrefix + "Mustache",     "_GuideMustache",  -0.5f,  0.5f,  0f),
            new Driven(null,       "Guide Darkening",      GuidePrefix + "Dark",         "_GuideDark",       0f,    1f,    0f),
            new Driven(null,       "Guide Photo Size",     GuidePrefix + "Photo",        "_GuidePhoto",      0f,    1f,    0f),
            // Frame time readout for the app's Performance Monitor (no menu control, not saved)
            new Driven(null,       "Performance Readout",  PerfParam,                    "_PerfOn",          0f,    1f,    0f),

            // Bypass 0 -> _Enabled 1 (effect on), Bypass 1 -> _Enabled 0 (raw camera)
            new Driven(null,       "Bypass",               BypassParam,                  "_Enabled",         1f,    0f,    1f),
            // Zebra thresholds in signal %; the dial's percentage is the level itself
            new Driven("Zebra High", "Highlight Level",    "LensFX/ZebraHighLevel",      "_ZebraHighLevel",  0f,  100f,   95f),
            new Driven("Zebra Low",  "Shadow Level",       "LensFX/ZebraLowLevel",       "_ZebraLowLevel",   0f,  100f,    5f),
            // Set this to the VRChat camera's Exposure so metering matches it (LensFX Controller
            // does this automatically). Dial 0..1 -> -10..+4 stops, 71.4% = 0.
            new Driven("Metering", "Exposure Match",       "LensFX/CamExposure",         "_CamExposure",   -10f,    4f,    0f),

            // Color. Temperature dial: 0 = 2500 K, 50% = 6500 K (neutral), 100% = 12000 K
            new Driven("White Balance", "Temperature",     WBTempParam,                  "_WBTemp01",        0f,    1f,    0.5f),
            new Driven("White Balance", "Tint",            "LensFX/WBTint",              "_WBTint",         -3f,    3f,    0f),
            // Beyond what Temperature and Tint reach, in stops (app only; the presets clear them)
            new Driven(null,       "Extra Red",            WBExtraRParam,                "_WBExtraR",       -6f,    6f,    0f),
            new Driven(null,       "Extra Blue",           WBExtraBParam,                "_WBExtraB",       -6f,    6f,    0f),
            new Driven("Color",    "Contrast",             "LensFX/Contrast",            "_Contrast",       -1f,    1f,    0f),
            new Driven("Color",    "Saturation",           "LensFX/Saturation",          "_Saturation",      0f,    2f,    1f),
            new Driven("Color",    "Dehaze",               "LensFX/Dehaze",              "_Dehaze",         -1f,    1f,    0f),
            // Dehaze: haze in the brightest spot's own color, as in Lightroom (app only)
            new Driven(null,       "Dehaze Color Shift",   DehazeTintParam,              "_DehazeTint",      0f,    1f,    0f),
            new Driven("Color",    "Vibrance",             "LensFX/Vibrance",            "_Vibrance",       -1f,    1f,    0f),
            // Auto exposure: on/off, Subject metering on/off, Compensation -4..+4 EV (50% = 0),
            // the most it may darken (-8..0 EV) or brighten (0..8 EV), Highlight Limit 0.5..100%
            // (100% = off)
            new Driven(null,       "Auto Exposure",        AEParam,                      "_AEOn",            0f,    1f,    0f),
            // Metering: dial = mode / 3 (0 Scene, 1 Subject, 2 Focus Highlights, 3 Depth Matrix);
            // Meter Subject (Depth Matrix): dial = choice / 4 (the shader rounds both)
            new Driven(null,       "Metering",             AEMeterParam,                 "_AEMeter",         0f,    3f,    3f),
            new Driven(null,       "Meter Subject",        AEMeterSubjParam,             "_AEMeterSubj",     0f,    4f,    0f),
            new Driven("AE Matrix", "Preserve Scene Brightness",           "LensFX/AEMood",              "_AEMood",          0f,    1f,  0.35f),
            new Driven("AE Matrix", "Highlight Priority",  "LensFX/AEHiPri",             "_AEHiPri",         0f,    1f,    1f),
            // Show AE Map: overlay of Depth Matrix's zones, roles and weights (preview only)
            new Driven(null,       "Show AE Map",          AEMapParam,                   "_AEMap",           0f,    1f,    0f),
            new Driven("AE Comp",  "Compensation",    "LensFX/AEComp",              "_AEComp",         -4f,    4f,    0f),
            // Smoothing: seconds to settle on a new reading (0..1 s), done in game (the meter
            // eases from the last frame's reading)
            new Driven("AE Comp",  "Smoothing",            "LensFX/AESmooth",            "_AESmooth",        0f,    1f,   0.2f),
            new Driven("AE Limits", "Lowest Correction", "LensFX/AEMin",             "_AEMin",          -8f,    0f,   -6f),
            new Driven("AE Limits", "Highest Correction", "LensFX/AEMax",            "_AEMax",           0f,    8f,    6f),
            new Driven("AE Limits", "Highlight Limit", "LensFX/AEClip",              "_AEClip",        0.5f,  100f,  0.5f),
            // AE Lock: the meter keeps the exposure it has (Compensation still applies). Not
            // saved, so the avatar always loads unlocked.
            new Driven(null,       "AE Lock",              AELockParam,                  "_AELock",          0f,    1f,    0f),
            // Lightroom-style tone: -100..+100, 50% = unchanged
            new Driven("Tone",     "Highlights",           "LensFX/Highlights",          "_ToneHighlights", -1f,    1f,    0f),
            new Driven("Tone",     "Shadows",              "LensFX/Shadows",             "_ToneShadows",    -1f,    1f,    0f),
            new Driven("Tone",     "Whites",               "LensFX/Whites",              "_ToneWhites",     -1f,    1f,    0f),
            new Driven("Tone",     "Blacks",               "LensFX/Blacks",              "_ToneBlacks",     -1f,    1f,    0f),

            // Ambient occlusion (needs the depth light, like the Background Mask)
            new Driven(null,       "Ambient Occlusion",    AOParam,                      "_AOOn",            0f,    1f,    0f),
            new Driven("Ambient Occlusion", "Strength",    "LensFX/AOStrength",          "_AOStrength",      0f,    2f,    1f),
            new Driven("Ambient Occlusion", "Radius",      "LensFX/AORadius",            "_AORadius01",      0f,    1f,    0.5f),
            new Driven("Ambient Occlusion", "Highlight Protection", "LensFX/AOHighlights", "_AOHighlights",   0f,    1f,    0.5f),
            // AO method: dial 0 = GTAO, 1/3 = RMAO, 2/3 = MSVO, 1 = Scalable AO (shader rounds 0..3)
            new Driven(null,       "AO Method",            AOMethodParam,                "_AOMethod",        0f,    6f,    0f),
            new Driven("AO Settings", "Quality",           "LensFX/AOQualityLevel",      "_AOQualityLevel01",0f,    1f,    0f),
            new Driven(null,       "Extended Quality",     AOQualityExtParam,            "_AOQualityExt",    0f,    1f,    0f),
            new Driven("AO Settings", "Smoothing",         "LensFX/AOSmooth",            "_AOSmooth",        0f,    6f,    2f),
            new Driven("AO Settings", "Thickness",         "LensFX/AOThickness",         "_AOThickness01",   0f,    1f,    0.5f),
            new Driven("AO Settings", "Color Bounce",      "LensFX/AOBounce",            "_AOBounce",        0f,    1f,    0.3f),
            new Driven(null,       "Show AO Only",         AOViewParam,                  "_AOView",          0f,    1f,    0f),
            // Screen-space reflections (needs the depth light too). Quality: 0 = 16 steps, 50% =
            // 32, 100% = 64 (log). Max Distance: 0 = 1 m .. 100% = 75 m (log), 91% = 50 m.
            new Driven(null,       "Reflections",          SSRParam,                     "_SSROn",           0f,    1f,    0f),
            new Driven(null,       "Floor Only",           SSRFloorParam,                "_SSRFloorOnly",    0f,    1f,    1f),
            new Driven("Reflections", "Strength",          "LensFX/SSRStrength",         "_SSRStrength",     0f,    1f,    0.3f),
            new Driven("Reflections", "Roughness",         "LensFX/SSRRoughness",        "_SSRRough",        0f,    1f,    0.1f),
            new Driven("Reflections", "Probe Fill",        "LensFX/SSRProbeFill",        "_SSRProbe",        0f,    1f,    0.2f),
            new Driven("SSR Settings", "Quality",          "LensFX/SSRQuality",          "_SSRQuality01",    0f,    1f,    0.5f),
            new Driven("SSR Settings", "Max Distance",     "LensFX/SSRMaxDistance",      "_SSRDist01",       0f,    1f,    0.90609f),
            // Stochastic: random rays shared between neighbouring pixels. Shared Rays 0 = 16,
            // 50% = 64, 100% = 256 (SSRShareChoices)
            new Driven(null,       "Use Stochastic SSR",   SSRStochParam,                "_SSRStoch",        0f,    1f,    1f),
            new Driven(null,       "Shared Rays",          SSRShareParam,                "_SSRShare",        0f,    1f,    0.5f),
            new Driven(null,       "Show Reflections Only", SSRViewParam,                "_SSRView",         0f,    1f,    0f),

            // Depth of field (needs the depth light too)
            new Driven(null,       "Depth of Field",       DofParam,                     "_DofOn",           0f,    1f,    0f),
            new Driven(null,       "Autofocus",            DofAFParam,                   "_DofAF",           0f,    1f,    0f),
            // dial 0..1 -> 0.1 m .. 100 m on a log scale in the shader; 0.392 = 1.5 m
            new Driven("DoF",      "Focus Distance",       "LensFX/DoFFocus",            "_DofFocus01",      0f,    1f,    0.392f),
            // dial 0..1 -> f/0.25 .. f/32 in stops; 0.286 = f/1, 0.498 = f/2.8 (below f/1 = a bigger sensor's blur)
            new Driven("DoF",      "Aperture",             "LensFX/DoFAperture",         "_DofFStop01",      0f,    1f,    0.498f),
            new Driven("AF Point", "AF Point X",           "LensFX/DoFAFX",              "_DofAFX",          0f,    1f,    0.5f),
            new Driven("AF Point", "AF Point Y",           "LensFX/DoFAFY",              "_DofAFY",          0f,    1f,    0.5f),
            // Area Autofocus: focus on what fills a circle around the AF point. Radius: dial 0..1 ->
            // 1% .. 50% of the frame height, log; 0.58859 = 10%
            new Driven(null,       "Area Autofocus",       DofAFAreaParam,               "_DofAFArea",       0f,    1f,    0f),
            new Driven("AF Point", "Area Radius",          "LensFX/DoFAFRadius",         "_DofAFRadius01",   0f,    1f,    0.58859f),
            // 0 round, 1..6 = 4..9 blades, 7 heart, 8 star, 9 donut, 10 paw, 11 fish (shader rounds)
            new Driven(null,       "Bokeh Shape",          DofShapeParam,                "_DofShape",        0f,   11f,    0f),
            new Driven("Bokeh",    "Shape Rotation",       "LensFX/DoFBladeRotation",    "_DofBladeRot01",   0f,    1f,    0f),
            new Driven("Bokeh",    "Blade Roundness",      "LensFX/DoFRoundness",        "_DofRoundness",    0f,    1f,    0f),
            new Driven("Bokeh",    "Cat's Eye",            "LensFX/DoFCatEye",           "_DofCatEye",       0f,    1.6f,  0f),
            new Driven("Bokeh",    "Oval",                 "LensFX/DoFOval",             "_DofSqueeze01",    0f,    1f,    0f),
            // 1x .. 16x, log (0.25 = 2x)
            // 1x .. 64x, log (1/6 = 2x, 2/3 = 16x); stops at 16x unless DoF Extended Quality is on
            new Driven("DoF Quality", "Quality",           "LensFX/DoFQuality",          "_DofQualityLevel01",0f,   1f,    0f),
            new Driven(null,       "DoF Extended Quality", DofQualityExtParam,           "_DofQualityExt",   0f,    1f,    0f),
            // Tilt-Shift on/off: Focus Tilt and Shift only work while it's on
            new Driven(null,       "Tilt-Shift",           TiltShiftParam,               "_TiltShift",       0f,    1f,    0f),
            // Focus tilt: dial 0..1 -> 0..88 degrees; direction a full turn (0 = top farther)
            new Driven("Tilt",     "Focus Tilt",           "LensFX/DoFTilt",             "_DofTilt01",       0f,    1f,    0f),
            new Driven("Tilt",     "Tilt Direction",       "LensFX/DoFTiltDir",          "_DofTiltDir01",    0f,    1f,    0f),
            // Shift (perspective correction): degrees the camera is tilted up / turned right; 50% = none
            new Driven("Tilt",     "Vertical Shift",       "LensFX/ShiftV",              "_ShiftV",        -45f,   45f,    0f),
            new Driven("Tilt",     "Horizontal Shift",     "LensFX/ShiftH",              "_ShiftH",        -45f,   45f,    0f),
            // Explosive bokeh (floral bloom lens look): on/off plus three 0..1 dials, 50% = the default look
            new Driven(null,       "Explosive Bokeh",      DofExplodeParam,              "_DofExplode",      0f,    1f,    0f),
            new Driven("Explosive", "Stretch",             "LensFX/DoFExpStretch",       "_DofExpStretch01", 0f,    1f,    0.5f),
            new Driven("Explosive", "Tip Sharpness",       "LensFX/DoFExpSharp",         "_DofExpSharp01",   0f,    1f,    0.5f),
            new Driven("Explosive", "Tip Glow",            "LensFX/DoFExpGlow",          "_DofExpGlow01",    0f,    2f,    0.5f),
            new Driven(null,       "Show Focus",           DofViewParam,                 "_DofView",         0f,    1f,    0f),
        };

        // The numbers of Calibrate World's correction, sent by the app: 12 for two color matrices
        // (-2..2), then 12 curve points for each of red, green and blue (0..2.4). Start = no change.
        static readonly Driven[] DrivenProps = ControlProps.Concat(Enumerable.Range(0, 48).Select(k =>
            new Driven(null, $"World Correction {k}", WorldFixPrefix + k.ToString("00"), "_WF" + k.ToString("00"),
                       k < 12 ? -2f : 0f, k < 12 ? 2f : 2.4f, k < 12 ? 0f : (k - 12) % 12 / 11f))).ToArray();

        // ---- Color ----
        const string WBTempParam = "LensFX/WBTemp";
        const string WBExtraRParam = "LensFX/WBExtraR";
        const string WBExtraBParam = "LensFX/WBExtraB";
        // White balance presets (menu buttons that set the Temperature dial and clear Tint)
        static readonly (string label, float kelvin)[] WhiteBalancePresets =
        {
            ("3200 K Tungsten", 3200f),
            ("4000 K Fluorescent", 4000f),
            ("5600 K Daylight", 5600f),
            ("6500 K Neutral (Default)", 6500f),
            ("7500 K Cloudy", 7500f),
            ("9000 K Shade", 9000f),
        };

        // Must match DialToKelvin in the shader: linear in mired on each half,
        // 0 = 2500 K, 0.5 = 6500 K, 1 = 12000 K
        static float KelvinToDial(float kelvin)
        {
            float m0 = 1e6f / 2500f, m5 = 1e6f / 6500f, m1 = 1e6f / 12000f, m = 1e6f / kelvin;
            return Mathf.Clamp01(m >= m5 ? 0.5f * (m0 - m) / (m0 - m5) : 0.5f + 0.5f * (m5 - m) / (m5 - m1));
        }

        const string BloomParam = "LensFX/Bloom";
        // ---- Anamorphic flare ----
        const string FlareParam = "LensFX/Flare";
        const string FlareShapeParam = "LensFX/FlareShape";
        static readonly (string label, float value)[] FlareShapes =
        {
            ("Anamorphic Streak", 0f),
            ("4-Point Star", 0.5f),
            ("6-Point Star", 1f),
        };
        const string FlareNeutralParam = "LensFX/FlareNeutral";
        const string DehazeTintParam = "LensFX/DehazeTint";
        const string FlareHueParam = "LensFX/FlareHue";
        const string FlareSatParam = "LensFX/FlareSat";
        // Flare color presets (menu buttons that set Hue and Color Strength)
        static readonly (string label, float hue, float sat)[] FlareColorPresets =
        {
            ("Classic Blue (Default)", 0.6f, 0.7f),
            ("Cyan", 0.52f, 0.7f),
            ("Purple", 0.75f, 0.6f),
            ("Amber", 0.09f, 0.75f),
            ("Red", 0.0f, 0.7f),
            ("White", 0.6f, 0.0f),
        };

        // ---- Ambient occlusion ----
        const string AOParam = "LensFX/AO";
        const string AOViewParam = "LensFX/AOView";
        const string SSRParam = "LensFX/SSR";                          // Reflections on/off
        const string SSRFloorParam = "LensFX/SSRFloorOnly";            // Reflections: Floor Only
        const string SSRStochParam = "LensFX/SSRStochastic";           // Reflections: Stochastic
        const string SSRShareParam = "LensFX/SSRSharedRays";           // Stochastic: rays shared per pixel
        const string SSRViewParam = "LensFX/SSRView";                  // Show Reflections Only (preview)
        static readonly (string label, float value)[] SSRShareChoices =
        {
            ("16 Shared Rays", 0f), ("64 Shared Rays", 0.5f), ("256 Shared Rays", 1f),
        };
        const string AOMethodParam = "LensFX/AOMethod";
        const string AOQualityExtParam = "LensFX/AOQualityExt";   // lets Quality go above 8x
        static readonly (string label, float value)[] AOMethods =
        {
            ("GTAO", 0f),
            ("GTAO Hybrid", 1f / 6f),
            ("RMAO (Ray-Marched)", 2f / 6f),
            ("Cone RMAO", 3f / 6f),
            ("MSVO", 4f / 6f),
            ("Scalable AO", 5f / 6f),
            ("SSAO '07", 1f),
        };

        // ---- Depth of field ----
        const string DofParam = "LensFX/DoF";
        const string DofAFParam = "LensFX/DoFAF";
        const string DofAFAreaParam = "LensFX/DoFAFArea";
        const string DofViewParam = "LensFX/DoFView";
        const string DofShapeParam = "LensFX/DoFShape";
        const string DofExplodeParam = "LensFX/DoFExplode";
        const string AEParam = "LensFX/AutoExposure";
        const string AEMeterParam = "LensFX/AEMetering";               // metering mode / 3
        const string AEMeterSubjParam = "LensFX/AEMeterSubject";       // Depth Matrix's subject / 4
        static readonly (string label, float value)[] AEMeterChoices =
        {
            ("Scene", 0f), ("Subject", 1f / 3f), ("Focus Highlights", 2f / 3f), ("Depth Matrix", 1f),
        };
        static readonly (string label, float value)[] AEMeterSubjChoices =
        {
            ("Auto", 0f), ("Follow Focus", 0.25f), ("AF Point", 0.5f), ("Nearest Subject", 0.75f), ("Whole Frame", 1f),
        };
        const string AELockParam = "LensFX/AELock";                    // AE Lock (not saved)
        const string CalibParam = "LensFX/Calib";                      // Calibrate World's chart (not saved)
        // Auto WB at Focus (none of it saved): the light's strength, and where it aims (0-2) and stands
        // (3-5) in the world, in metres from its centre. LensFX Controller uses the same two numbers.
        const string FocusLevelParam = "LensFX/FLLevel";
        const string FocusPlacePrefix = "LensFX/FL";
        const float FocusLightSpan = 4096f, FocusLightFull = 12f, FocusLightFaint = 0.0005f;
        const string FocusLightName = "LensFX Focus Light";
        const string WorldPrefabPath = "Assets/LensFX/LensFX_World.prefab";
        const string WorldFixParam = "LensFX/WorldFix";                // its correction's strength (not saved)
        const string WorldFixPrefix = "LensFX/WF";                     // and its 48 numbers (not saved)
        const string HDRPhotoParam = "LensFX/HDRPhoto";                // HDR Photo (not saved)
        const string PreCapNoteParam = "LensFX/PreCapNote";            // Pre-Capture sign (not saved)
        const string GuidePrefix = "LensFX/Guide";                     // Framing guide (not saved)
        const string PerfParam = "LensFX/Perf";                        // Performance Monitor readout (not saved)
        const string AEMapParam = "LensFX/AEMap";                      // Show AE Map overlay
        const string TiltShiftParam = "LensFX/TiltShift";            // Focus Tilt and Shift on/off
        const string DofQualityExtParam = "LensFX/DoFQualityExt";   // lets DoF Quality go above 16x
        // Dial value = shape index / 11 (the shader rounds dial * 11)
        static readonly (string label, float value)[] DofBladeChoices =
        {
            ("Round (Default)", 0f),
            ("4 Blades", 1f / 11f),
            ("5 Blades", 2f / 11f),
            ("6 Blades", 3f / 11f),
            ("7 Blades", 4f / 11f),
            ("8 Blades", 5f / 11f),
            ("9 Blades", 6f / 11f),
        };
        static readonly (string label, float value)[] DofSpecialShapes =
        {
            ("Heart", 7f / 11f),
            ("Star", 8f / 11f),
            ("Donut (Mirror Lens)", 9f / 11f),
            ("Paw Print", 10f / 11f),
            ("Fish", 1f),
        };

        const string FalseColorParam = "LensFX/FalseColor";
        const string ZebraHighParam = "LensFX/ZebraHigh";
        const string ZebraLowParam = "LensFX/ZebraLow";

        // ---- Background Mask (Pop-Out Over Bars (GTA), Background Exposure, Highlight Recovery) ----
        const string PopDepthParam = "LensFX/PopDepth";        // Background Mask (name kept for saved values)
        const string PopOutParam = "LensFX/PopOut";            // Pop-Out Over Bars (GTA)
        const string PopFollowParam = "LensFX/PopFollow";      // the split follows the focus distance
        const string BackdropParam = "LensFX/Backdrop";        // a picture replaces the background
        const string BackdropImageParam = "LensFX/BackdropImage"; // which one: number / (MaxBackdrops - 1)
        const string BackdropBlurParam = "LensFX/BackdropBlur"; // blurred with Depth of Field
        // One unused parameter per picture; its name tells LensFX Controller what the picture is called
        const string BackdropNamePrefix = "LensFX/BackdropName/";
        const string BackdropFrontPrefix = "LensFX/BackdropFG/";       // + the number of a picture that has a foreground
        const string FrontSuffix = "_FG";                      // "name_FG.png" goes over the subject with "name.png"
        const string BackdropFolder = "Assets/LensFX Backdrops"; // your pictures (never changed)
        const string BackdropAsset = RootFolder + "/LensFX_Backdrops.asset";
        const string BackdropTag = "LensFXBackdrops";          // on the material: what's packed
        const int MaxBackdrops = 32;                           // must match the shader and the app
        const int BackdropWidth = 1920, BackdropHeight = 1080;
        const string SideParam = "LensFX/BeforeAfter";        // the picture's middle twice, side by side
        const string SideLineParam = "LensFX/BeforeAfterLine";
        const string SideLabelsParam = "LensFX/BeforeAfterLabels";
        const string HiRecParam = "LensFX/BgHiRec";            // Highlight Recovery
        const string BarWhiteParam = "LensFX/BarWhite";       // white bars instead of the Bar Color
        const string WobbleParam = "LensFX/BarWobble";        // tilt swings between -Bar Tilt and +Bar Tilt
        // 1 = whole effect off (the camera shows the raw picture). No menu control: the LensFX
        // Controller's "Capture FX + Raw" flips it for a moment. Never saved, so it can't get stuck.
        const string BypassParam = "LensFX/Bypass";
        const string DepthLightName = "LensFX Depth Light";
        // The removed "Avatars Over Bars" option tagged the Poiyomi materials it changed with this
        const string StencilBackupTag = "LensFXStencilBackup";

        // Reset / preset buttons: pressing sets LensFX/Reset to `id`; a Parameter Driver sets the
        // listed parameters (locally, since they're unsynced). Resets put sliders back to their
        // DrivenProps defaults; white balance presets set the Temperature dial to a Kelvin value.
        const string ResetParam = "LensFX/Reset";
        const string ResetLayer = "LensFX Reset";
        struct ParamSet
        {
            public string param;
            public float value;
            public ParamSet(string param, float value) { this.param = param; this.value = value; }
        }

        struct ResetButton
        {
            public string menu, label;
            public int id;
            public ParamSet[] sets;
            public ResetButton(string menu, string label, int id, ParamSet[] sets)
            {
                this.menu = menu; this.label = label; this.id = id; this.sets = sets;
            }
        }

        static readonly ResetButton[] Resets = BuildResets();

        static ResetButton[] BuildResets()
        {
            var list = new List<ResetButton>
            {
                new ResetButton("Lens",  "Reset Distortion",           1, Defaults("LensFX/Distortion", "LensFX/Mustache")),
                new ResetButton("Lens",  "Reset Chromatic Aberration", 2, Defaults("LensFX/ChromaticAberration")),
                new ResetButton("Bloom", "Reset Bloom",                3, Defaults("LensFX/BloomIntensity", "LensFX/BloomThreshold", "LensFX/BloomRadius")),
                new ResetButton("Background Mask", "Reset Background Mask", 4, Defaults("LensFX/PopDistance", "LensFX/PopBehind", BackdropBlurParam, "LensFX/BgExposure",
                    "LensFX/BarTilt", "LensFX/BarWobbleSpeed", "LensFX/BgKeepHi", "LensFX/BgSpacing", "LensFX/BgBoost")),
                new ResetButton("Color", "Reset Color",                5, Defaults(WBTempParam, "LensFX/WBTint", WBExtraRParam, WBExtraBParam, "LensFX/Contrast", "LensFX/Saturation",
                    "LensFX/Dehaze", DehazeTintParam, "LensFX/Vibrance")),
                new ResetButton("Ambient Occlusion", "Reset AO",       6, Defaults("LensFX/AOStrength", "LensFX/AORadius", "LensFX/AOHighlights",
                    "LensFX/AOQualityLevel", "LensFX/AOSmooth", "LensFX/AOThickness", "LensFX/AOBounce")),
                new ResetButton("Flare", "Reset Flare",                7, Defaults("LensFX/FlareIntensity", "LensFX/FlareThreshold",
                    "LensFX/FlareLength", "LensFX/FlareAngle", "LensFX/FlareFalloff", "LensFX/FlareThickness",
                    FlareHueParam, FlareSatParam, FlareNeutralParam)),
                new ResetButton("Tone",  "Reset Tone",                 8, Defaults("LensFX/Highlights", "LensFX/Shadows",
                    "LensFX/Whites", "LensFX/Blacks")),
                new ResetButton("Tilt",  "Reset Tilt-Shift",          40, Defaults("LensFX/DoFTilt", "LensFX/DoFTiltDir",
                    "LensFX/ShiftV", "LensFX/ShiftH")),
                new ResetButton("Explosive", "Reset Explosive",       41, Defaults("LensFX/DoFExpStretch", "LensFX/DoFExpSharp",
                    "LensFX/DoFExpGlow")),
                new ResetButton("Auto Exposure", "Reset Auto Exposure", 42, Defaults("LensFX/AEComp", "LensFX/AEMin",
                    "LensFX/AEMax", "LensFX/AEClip", "LensFX/AEMood", "LensFX/AEHiPri", "LensFX/AESmooth", AELockParam)),
                new ResetButton("Reflections", "Reset Reflections", 43, Defaults("LensFX/SSRStrength", "LensFX/SSRRoughness",
                    "LensFX/SSRProbeFill", "LensFX/SSRQuality", "LensFX/SSRMaxDistance", SSRFloorParam, SSRStochParam,
                    SSRShareParam)),
                new ResetButton("Bokeh", "Reset Bokeh",               30, Defaults(DofShapeParam,
                    "LensFX/DoFBladeRotation", "LensFX/DoFRoundness", "LensFX/DoFCatEye", "LensFX/DoFOval",
                    "LensFX/DoFQuality")),
            };
            for (int i = 0; i < FlareColorPresets.Length; i++)
            {
                var sets = new[]
                {
                    new ParamSet(FlareHueParam, FlareColorPresets[i].hue),
                    new ParamSet(FlareSatParam, FlareColorPresets[i].sat),
                    new ParamSet(FlareNeutralParam, 0f),        // picking a color means using it
                };
                list.Add(new ResetButton("Flare Color", FlareColorPresets[i].label, 20 + i, sets));
            }
            for (int i = 0; i < WhiteBalancePresets.Length; i++)
            {
                var sets = new[]
                {
                    new ParamSet(WBTempParam, KelvinToDial(WhiteBalancePresets[i].kelvin)),
                    new ParamSet("LensFX/WBTint", DefaultDialOf("LensFX/WBTint")),
                    new ParamSet(WBExtraRParam, DefaultDialOf(WBExtraRParam)),
                    new ParamSet(WBExtraBParam, DefaultDialOf(WBExtraBParam)),
                };
                list.Add(new ResetButton("White Balance", WhiteBalancePresets[i].label, 10 + i, sets));
            }
            return list.ToArray();
        }

        static float DefaultDialOf(string param) => DrivenProps.First(d => d.param == param).DefaultDial;
        static ParamSet[] Defaults(params string[] parameters) =>
            parameters.Select(p => new ParamSet(p, DefaultDialOf(p))).ToArray();

        // ------------------------------------------------------------------ menus

        [MenuItem("Tools/LensFX/Install on Selected Avatar")]
        static void InstallMenu() => Install(Selection.activeGameObject);

        [MenuItem("Tools/LensFX/Remove from Selected Avatar")]
        static void RemoveMenu() => Remove(Selection.activeGameObject);

        [MenuItem("Tools/LensFX/Install on Selected Avatar", true)]
        [MenuItem("Tools/LensFX/Remove from Selected Avatar", true)]
        [MenuItem("GameObject/LensFX/Install on This Avatar", true)]
        [MenuItem("GameObject/LensFX/Remove from This Avatar", true)]
        static bool ValidateSelection() =>
            Selection.activeGameObject != null &&
            Selection.activeGameObject.GetComponentInParent<VRCAvatarDescriptor>(true) != null;

        [MenuItem("GameObject/LensFX/Install on This Avatar", false, 20)]
        static void InstallFromHierarchy(MenuCommand cmd)
        {
            if (IsFirstOfSelection(cmd)) Install(Selection.activeGameObject);
        }

        [MenuItem("GameObject/LensFX/Remove from This Avatar", false, 21)]
        static void RemoveFromHierarchy(MenuCommand cmd)
        {
            if (IsFirstOfSelection(cmd)) Remove(Selection.activeGameObject);
        }

        // Hierarchy menu items run once per selected object; only act once
        static bool IsFirstOfSelection(MenuCommand cmd) =>
            Selection.objects.Length <= 1 || cmd.context == null || cmd.context == Selection.objects[0];

        // ------------------------------------------------------------------ install

        static void Install(GameObject selected)
        {
            var avatar = selected != null ? selected.GetComponentInParent<VRCAvatarDescriptor>(true) : null;
            if (avatar == null) { Fail("Select your avatar (or anything inside it) first."); return; }

            var shader = LoadShader();
            if (shader == null)
            {
                Fail($"Couldn't find the shader \"{ShaderName}\". Re-import the LensFX package.");
                return;
            }

            Undo.SetCurrentGroupName("Install LensFX");
            int undoGroup = Undo.GetCurrentGroup();
            try
            {
                // Run the whole build twice. On a first-ever install Unity can drop changes made to
                // files it has only just created; the second pass works on files that already
                // exist, exactly like running Install again by hand. One undo step covers both.
                var first = InstallCore(avatar, shader, undoGroup, null);
                if (first == null) return;
                AssetDatabase.SaveAssets();
                var second = InstallCore(avatar, shader, undoGroup, first.StencilNote);
                if (second == null) return;

                Selection.activeGameObject = second.Lens;
                EditorGUIUtility.PingObject(second.Lens);
                EditorUtility.DisplayDialog("LensFX", second.Message, "OK");
            }
            catch (Exception e)
            {
                // Never leave a half-finished install behind: roll back everything Undo recorded
                Debug.LogException(e);
                Undo.RevertAllDownToGroup(undoGroup);
                AssetDatabase.SaveAssets();
                Fail("Install failed and was rolled back, so your avatar is unchanged.\n\n" +
                     $"{e.GetType().Name}: {e.Message}\n\n" +
                     "The full error is in the Console (Window > General > Console). Please send it over.");
            }
        }

        class InstallResult
        {
            public string Message;
            public string StencilNote;
            public GameObject Lens;
        }

        static InstallResult InstallCore(VRCAvatarDescriptor avatar, Shader shader, int undoGroup, string carriedStencilNote)
        {
            BuiltMenus.Clear();

            string folder = $"{GeneratedFolder}/{SafeName(avatar.gameObject.name)}";
            string clipFolder = folder + "/Clips";
            EnsureFolder(clipFolder);

            var mat = GetOrCreateMaterial(shader);
            var backdrops = PackBackdrops(mat, out var backdropFronts, out string backdropNote);

            var fx = GetOrCreateFX(avatar, folder);
            if (fx == null) return null;
            var exParams = GetOrCreateParameters(avatar, folder);
            var rootMenu = GetOrCreateMenu(avatar, folder);

            var lens = BuildLensObject(avatar, mat);
            string path = AnimationUtility.CalculateTransformPath(lens.transform, avatar.transform);
            var depthLight = BuildDepthLight(lens);
            BuildMarker(lens);
            var card = BuildCard(avatar);
            string cardPath = AnimationUtility.CalculateTransformPath(card.transform, avatar.transform);
            string lightPath = AnimationUtility.CalculateTransformPath(depthLight.transform, avatar.transform);
            var focusLight = BuildFocusLight(avatar, out var focusParts);
            string focusPath = AnimationUtility.CalculateTransformPath(focusLight.transform, avatar.transform);
            // Undo what the removed "Avatars Over Bars" option did to Poiyomi materials
            int stencilRestored = RestorePoiyomiStencil(avatar, out int stencilLocked);
            string stencilNote = stencilRestored == 0 && stencilLocked == 0 ? carriedStencilNote :
                $"Restored stencil settings on {stencilRestored} Poiyomi material(s) from the old Avatars Over Bars option" +
                (stencilLocked > 0 ? $"; {stencilLocked} are locked - unlock them and run Install again to restore those too" : "");

            Undo.RecordObject(fx, "Install LensFX");

            // Clear out every LensFX layer from this or older versions, plus their blend trees
            RemoveLensFXLayers(fx);
            DeleteOldMotionTimeClips(folder);
            foreach (var old in new[] { "Held", "Dropped" })        // the card could be dropped in Builds 98 and 99
                AssetDatabase.DeleteAsset($"{clipFolder}/LensFX_Card_{old}.anim");
            foreach (var old in new[] { "Track_Min", "Track_Max", "Hide_Shown", "Hide_Hidden" })     // only in Builds 142 to 147
                AssetDatabase.DeleteAsset($"{clipFolder}/LensFX_{old}.anim");
            foreach (var old in new[] { "LensFX_Invisible.mat", "Shaders/LensFXInvisible.shader", "Generated/Upload" })   // 149 and 150
                AssetDatabase.DeleteAsset($"{RootFolder}/{old}");

            // ---- Local-only layer ----
            var activeBinding = EditorCurveBinding.FloatCurve(path, typeof(GameObject), "m_IsActive");
            var cardActive = EditorCurveBinding.FloatCurve(cardPath, typeof(GameObject), "m_IsActive");
            AnimationClip ActiveClip(string file, float v) => MakeClip(clipFolder, file, new[]
            {
                (activeBinding, AnimationCurve.Constant(0f, 1f / 60f, v)),
                (cardActive, AnimationCurve.Constant(0f, 1f / 60f, v)),
                (EditorCurveBinding.FloatCurve(focusPath, typeof(GameObject), "m_IsActive"), AnimationCurve.Constant(0f, 1f / 60f, v)),
            });
            var onClip = ActiveClip("LensFX_On.anim", 1f);
            var offClip = ActiveClip("LensFX_Off.anim", 0f);

            // Reuse IsLocal as whatever type the controller already has; never delete or retype it
            string localNote = "";
            var existingLocal = fx.parameters.FirstOrDefault(p => p.name == LocalParam);
            var localType = existingLocal != null ? existingLocal.type : AnimatorControllerParameterType.Bool;
            if (existingLocal == null)
            {
                fx.AddParameter(LocalParam, AnimatorControllerParameterType.Bool);
            }
            else if (localType == AnimatorControllerParameterType.Trigger)
            {
                Fail("Your FX controller has \"IsLocal\" as a Trigger, which can't be used. Change it to Bool and run again.");
                Undo.RevertAllDownToGroup(undoGroup);
                return null;
            }
            else if (localType != AnimatorControllerParameterType.Bool)
            {
                localNote = $" (reused your {localType} IsLocal)";
            }
            bool isBool = localType == AnimatorControllerParameterType.Bool;

            var localSm = AddFreshLayer(fx, LocalLayer);
            var offState = localSm.AddState("Off");
            offState.motion = offClip;
            offState.writeDefaultValues = false;
            var onState = localSm.AddState("On (local)");
            onState.motion = onClip;
            onState.writeDefaultValues = false;
            localSm.defaultState = offState;

            var toOn = offState.AddTransition(onState);
            toOn.hasExitTime = false;
            toOn.duration = 0f;
            if (isBool) toOn.AddCondition(AnimatorConditionMode.If, 0f, LocalParam);
            else toOn.AddCondition(AnimatorConditionMode.Greater, 0.5f, LocalParam);

            var toOff = onState.AddTransition(offState);
            toOff.hasExitTime = false;
            toOff.duration = 0f;
            if (isBool) toOff.AddCondition(AnimatorConditionMode.IfNot, 0f, LocalParam);
            else toOff.AddCondition(AnimatorConditionMode.Less, 0.5f, LocalParam);

            // ---- Controls layer: one Direct blend tree, a 1D child per parameter ----
            EnsureFloatParam(fx, OneParam, 1f);

            var plist = (exParams.parameters ?? Array.Empty<VRCExpressionParameters.Parameter>()).ToList();
            var rootTree = new BlendTree
            {
                name = ControlsLayer,
                blendType = BlendTreeType.Direct,
                hideFlags = HideFlags.HideInHierarchy,
            };
            AssetDatabase.AddObjectToAsset(rootTree, fx);

            var children = new List<ChildMotion>();
            Undo.RecordObject(mat, "Install LensFX");
            foreach (var d in DrivenProps)
            {
                var binding = EditorCurveBinding.FloatCurve(path, typeof(SkinnedMeshRenderer), "material." + d.prop);
                string baseName = "LensFX_" + d.prop.TrimStart('_');
                var loCurves = new List<(EditorCurveBinding binding, AnimationCurve curve)>
                    { (binding, AnimationCurve.Constant(0f, 1f / 60f, d.min)) };
                var hiCurves = new List<(EditorCurveBinding binding, AnimationCurve curve)>
                    { (binding, AnimationCurve.Constant(0f, 1f / 60f, d.max)) };
                if (d.param == CalibParam)      // the gray card shows itself while the app reads it
                {
                    var onCard = EditorCurveBinding.FloatCurve(cardPath, typeof(MeshRenderer), "material." + d.prop);
                    loCurves.Add((onCard, AnimationCurve.Constant(0f, 1f / 60f, d.min)));
                    hiCurves.Add((onCard, AnimationCurve.Constant(0f, 1f / 60f, d.max)));
                }
                AnimationClip faint = null;     // the focus light: only 0 switches it off
                if (d.param == FocusLevelParam)
                {
                    string lamp = AnimationUtility.CalculateTransformPath(focusParts[6], avatar.transform);
                    var bright = EditorCurveBinding.FloatCurve(lamp, typeof(Light), "m_Intensity");
                    var lit = EditorCurveBinding.FloatCurve(lamp, typeof(Light), "m_Enabled");
                    List<(EditorCurveBinding, AnimationCurve)> At(float v) => new List<(EditorCurveBinding, AnimationCurve)>
                    {
                        (binding, AnimationCurve.Constant(0f, 1f / 60f, v)),
                        (bright, AnimationCurve.Constant(0f, 1f / 60f, v * FocusLightFull)),
                        (lit, AnimationCurve.Constant(0f, 1f / 60f, v > 0f ? 1f : 0f)),
                    };
                    loCurves = At(0f);
                    hiCurves = At(1f);
                    faint = MakeClip(clipFolder, baseName + "_Faint.anim", At(FocusLightFaint));
                }
                else if (d.param.StartsWith(FocusPlacePrefix, StringComparison.Ordinal))
                {
                    // Its place and aim: one object inside the other for x, y and z
                    int part = d.param[d.param.Length - 1] - '0';
                    string at = AnimationUtility.CalculateTransformPath(focusParts[part], avatar.transform);
                    for (int axis = 0; axis < 3; axis++)
                    {
                        var move = EditorCurveBinding.FloatCurve(at, typeof(Transform), "m_LocalPosition." + "xyz"[axis]);
                        bool own = axis == part % 3;
                        loCurves.Add((move, AnimationCurve.Constant(0f, 1f / 60f, own ? d.min : 0f)));
                        hiCurves.Add((move, AnimationCurve.Constant(0f, 1f / 60f, own ? d.max : 0f)));
                    }
                }
                var lo = MakeClip(clipFolder, baseName + "_Min.anim", loCurves);
                var hi = MakeClip(clipFolder, baseName + "_Max.anim", hiCurves);

                var tree = new BlendTree
                {
                    name = d.param,
                    blendType = BlendTreeType.Simple1D,
                    blendParameter = d.param,
                    useAutomaticThresholds = false,
                    hideFlags = HideFlags.HideInHierarchy,
                };
                AssetDatabase.AddObjectToAsset(tree, fx);
                tree.AddChild(lo, 0f);
                if (faint != null) tree.AddChild(faint, FocusLightFaint);
                tree.AddChild(hi, 1f);
                children.Add(new ChildMotion { motion = tree, directBlendParameter = OneParam, timeScale = 1f });

                EnsureFloatParam(fx, d.param, d.DefaultDial);

                plist.RemoveAll(p => p != null && p.name == d.param);
                plist.Add(new VRCExpressionParameters.Parameter
                {
                    name = d.param,
                    valueType = VRCExpressionParameters.ValueType.Float,
                    defaultValue = d.DefaultDial,
                    saved = d.param != BypassParam && d.param != SideParam && d.param != AELockParam && d.param != PerfParam
                            && d.param != PreCapNoteParam && d.param != HDRPhotoParam && d.param != CalibParam
                            && d.param != WorldFixParam && !d.param.StartsWith(WorldFixPrefix)
                            && !d.param.StartsWith(FocusPlacePrefix, StringComparison.Ordinal)
                            && !d.param.StartsWith(GuidePrefix),
                    networkSynced = false,
                });

                mat.SetFloat(d.prop, d.def); // editor preview matches the in-game starting value
            }
            // The depth light runs while the Background Mask, Ambient Occlusion OR Depth of Field
            // is on: a 2D tree over the first two toggles, off only at (0, 0), inside a 1D tree
            // over Depth of Field (on at 1 whatever the others are). (Separate clips writing the
            // same property in a Direct tree would add up instead.)
            {
                var lightBinding = EditorCurveBinding.FloatCurve(lightPath, typeof(Light), "m_Enabled");
                var lightOff = MakeClip(clipFolder, "LensFX_DepthLight_Off.anim", lightBinding, AnimationCurve.Constant(0f, 1f / 60f, 0f));
                var lightOn = MakeClip(clipFolder, "LensFX_DepthLight_On.anim", lightBinding, AnimationCurve.Constant(0f, 1f / 60f, 1f));
                var lightTree = new BlendTree
                {
                    name = "LensFX Depth Light",
                    blendType = BlendTreeType.FreeformCartesian2D,
                    blendParameter = PopDepthParam,
                    blendParameterY = AOParam,
                    useAutomaticThresholds = false,
                    hideFlags = HideFlags.HideInHierarchy,
                };
                AssetDatabase.AddObjectToAsset(lightTree, fx);
                lightTree.AddChild(lightOff, new Vector2(0f, 0f));
                lightTree.AddChild(lightOn, new Vector2(1f, 0f));
                lightTree.AddChild(lightOn, new Vector2(0f, 1f));
                lightTree.AddChild(lightOn, new Vector2(1f, 1f));
                var dofLightTree = new BlendTree
                {
                    name = "LensFX Depth Light (DoF)",
                    blendType = BlendTreeType.Simple1D,
                    blendParameter = DofParam,
                    useAutomaticThresholds = false,
                    hideFlags = HideFlags.HideInHierarchy,
                };
                AssetDatabase.AddObjectToAsset(dofLightTree, fx);
                dofLightTree.AddChild(lightTree, 0f);
                dofLightTree.AddChild(lightOn, 1f);
                // ...and while Auto Exposure meters by depth (every metering mode but Scene):
                // Auto Exposure on and Metering above Scene = on, the trees above otherwise
                var aeMeterTree = new BlendTree
                {
                    name = "LensFX Depth Light (Metering)",
                    blendType = BlendTreeType.Simple1D,
                    blendParameter = AEMeterParam,
                    useAutomaticThresholds = false,
                    hideFlags = HideFlags.HideInHierarchy,
                };
                AssetDatabase.AddObjectToAsset(aeMeterTree, fx);
                aeMeterTree.AddChild(dofLightTree, 0f);
                aeMeterTree.AddChild(lightOn, 1f / 3f);
                aeMeterTree.AddChild(lightOn, 1f);
                var aeLightTree = new BlendTree
                {
                    name = "LensFX Depth Light (Auto Exposure)",
                    blendType = BlendTreeType.Simple1D,
                    blendParameter = AEParam,
                    useAutomaticThresholds = false,
                    hideFlags = HideFlags.HideInHierarchy,
                };
                AssetDatabase.AddObjectToAsset(aeLightTree, fx);
                aeLightTree.AddChild(dofLightTree, 0f);
                aeLightTree.AddChild(aeMeterTree, 1f);
                // ...and always while Reflections is on
                var ssrLightTree = new BlendTree
                {
                    name = "LensFX Depth Light (Reflections)",
                    blendType = BlendTreeType.Simple1D,
                    blendParameter = SSRParam,
                    useAutomaticThresholds = false,
                    hideFlags = HideFlags.HideInHierarchy,
                };
                AssetDatabase.AddObjectToAsset(ssrLightTree, fx);
                ssrLightTree.AddChild(aeLightTree, 0f);
                ssrLightTree.AddChild(lightOn, 1f);
                // ...and always while the Backdrop is on
                var backdropLightTree = new BlendTree
                {
                    name = "LensFX Depth Light (Backdrop)",
                    blendType = BlendTreeType.Simple1D,
                    blendParameter = BackdropParam,
                    useAutomaticThresholds = false,
                    hideFlags = HideFlags.HideInHierarchy,
                };
                AssetDatabase.AddObjectToAsset(backdropLightTree, fx);
                backdropLightTree.AddChild(ssrLightTree, 0f);
                backdropLightTree.AddChild(lightOn, 1f);
                // ...and while Auto WB at Focus looks for what's in focus (color chart 7 of 8)
                var focusReadTree = new BlendTree
                {
                    name = "LensFX Depth Light (Auto WB at Focus)",
                    blendType = BlendTreeType.Simple1D,
                    blendParameter = CalibParam,
                    useAutomaticThresholds = false,
                    hideFlags = HideFlags.HideInHierarchy,
                };
                AssetDatabase.AddObjectToAsset(focusReadTree, fx);
                focusReadTree.AddChild(backdropLightTree, 0f);
                focusReadTree.AddChild(backdropLightTree, 6f / 8f);
                focusReadTree.AddChild(lightOn, 7f / 8f);
                focusReadTree.AddChild(lightOn, 1f);
                children.Add(new ChildMotion { motion = focusReadTree, directBlendParameter = OneParam, timeScale = 1f });
            }
            // Hide My Avatar: hidden while the box is ticked, except while the app says that the camera is closed
            {
                var marker = EditorCurveBinding.FloatCurve(path, typeof(SkinnedMeshRenderer), LensFXHideAtUpload.Marker);
                var shown = MakeClip(clipFolder, "LensFX_HideMe_Off.anim", marker, AnimationCurve.Constant(0f, 1f / 60f, 0f));
                var hidden = MakeClip(clipFolder, "LensFX_HideMe_On.anim", marker, AnimationCurve.Constant(0f, 1f / 60f, 1f));
                BlendTree Tree(string name, string param, params (Motion motion, float at)[] steps)
                {
                    var t = new BlendTree
                    {
                        name = name,
                        blendType = BlendTreeType.Simple1D,
                        blendParameter = param,
                        useAutomaticThresholds = false,
                        hideFlags = HideFlags.HideInHierarchy,
                    };
                    AssetDatabase.AddObjectToAsset(t, fx);
                    foreach (var step in steps) t.AddChild(step.motion, step.at);
                    return t;
                }
                var byCamera = Tree("LensFX Hide My Avatar (camera)", HideAppParam,
                                    (hidden, 0f), (hidden, 0.15f), (shown, 0.2f), (shown, 0.3f), (hidden, 0.35f), (hidden, 1f));
                var byBox = Tree("LensFX Hide My Avatar", HideParam, (shown, 0f), (shown, 0.45f), (byCamera, 0.55f), (byCamera, 1f));
                children.Add(new ChildMotion { motion = byBox, directBlendParameter = OneParam, timeScale = 1f });
                foreach (var n in new[] { HideParam, HideAppParam })
                {
                    EnsureFloatParam(fx, n, 0f);
                    plist.RemoveAll(p => p != null && p.name == n);
                    plist.Add(new VRCExpressionParameters.Parameter
                    {
                        name = n,
                        valueType = VRCExpressionParameters.ValueType.Float,
                        defaultValue = 0f,
                        saved = false,
                        networkSynced = false,
                    });
                }
            }
            rootTree.children = children.ToArray();
            EditorUtility.SetDirty(mat);

            var controlsSm = AddFreshLayer(fx, ControlsLayer);
            var controlsState = controlsSm.AddState("Controls");
            controlsState.motion = rootTree;
            // Direct blend tree layers are normally WD On, even in WD Off controllers. Every
            // property here is driven every frame, so nothing gets reset to defaults.
            controlsState.writeDefaultValues = true;
            controlsSm.defaultState = controlsState;
            EditorUtility.SetDirty(fx);

            // ---- Reset layer: Idle <-> one state per reset button, each with a Parameter Driver ----
            EnsureParam(fx, ResetParam, AnimatorControllerParameterType.Int);
            var resetSm = AddFreshLayer(fx, ResetLayer);
            var idle = resetSm.AddState("Idle");
            idle.writeDefaultValues = false;
            resetSm.defaultState = idle;
            foreach (var r in Resets)
            {
                var st = resetSm.AddState(r.label);
                st.writeDefaultValues = false;
                var driver = st.AddStateMachineBehaviour<VRCAvatarParameterDriver>();
                driver.localOnly = true;
                driver.parameters = r.sets.Select(ps => new VRC_AvatarParameterDriver.Parameter
                {
                    type = VRC_AvatarParameterDriver.ChangeType.Set,
                    name = ps.param,
                    value = ps.value,
                }).ToList();

                var toReset = idle.AddTransition(st);
                toReset.hasExitTime = false;
                toReset.duration = 0f;
                toReset.AddCondition(AnimatorConditionMode.Equals, r.id, ResetParam);

                var back = st.AddTransition(idle);
                back.hasExitTime = false;
                back.duration = 0f;
                back.AddCondition(AnimatorConditionMode.NotEqual, r.id, ResetParam);
            }

            plist.RemoveAll(p => p != null && p.name == ResetParam);
            plist.Add(new VRCExpressionParameters.Parameter
            {
                name = ResetParam,
                valueType = VRCExpressionParameters.ValueType.Int,
                defaultValue = 0f,
                saved = false,
                networkSynced = false,
            });
            EditorUtility.SetDirty(fx);

            // The pictures' names for LensFX Controller, and which have a foreground (nothing reads
            // these in the avatar)
            var nameParams = backdrops.Select(BackdropNameParam)
                .Concat(backdropFronts.Select(k => BackdropFrontPrefix + k.ToString("00"))).ToList();
            foreach (var n in nameParams)
            {
                EnsureParam(fx, n, AnimatorControllerParameterType.Bool);
                plist.RemoveAll(p => p != null && p.name == n);
                plist.Add(new VRCExpressionParameters.Parameter
                {
                    name = n,
                    valueType = VRCExpressionParameters.ValueType.Bool,
                    defaultValue = 0f,
                    saved = false,
                    networkSynced = false,
                });
            }
            EditorUtility.SetDirty(fx);

            // Drop LensFX parameters this version no longer uses (e.g. LensFX/PopStencil), and the
            // names of pictures that are gone
            var current = new HashSet<string>(DrivenProps.Select(d => d.param).Concat(nameParams)) { ResetParam, OneParam, HideParam, HideAppParam };
            plist.RemoveAll(p => p != null && p.name != null && p.name.StartsWith(ParamPrefix) && !current.Contains(p.name));
            int stale;
            while ((stale = Array.FindIndex(fx.parameters, p => p.name.StartsWith(ParamPrefix) && !current.Contains(p.name))) >= 0)
                fx.RemoveParameter(stale);

            Undo.RecordObject(exParams, "Install LensFX");
            exParams.parameters = plist.ToArray();
            EditorUtility.SetDirty(exParams);

            // ---- Menus ----
            var aspectMenu = BuildMenu($"{folder}/LensFX_AspectMenu.asset",
                Presets.Take(VRCExpressionsMenu.MAX_CONTROLS)
                       .Select(p => Toggle(p.label, AspectParam, ValueFor(p.aspect))));

            var styleMenu = BuildMenu($"{folder}/LensFX_VignetteStyleMenu.asset",
                VignetteStyles.Select(s => Toggle(s.label, StyleParam, s.value)));

            // Focus & Bokeh (depth of field)
            // Bokeh Shape: Round + 4..9 blades (7) and More Shapes (8 = the menu's limit)
            var dofMoreShapesMenu = BuildMenu($"{folder}/LensFX_DoFMoreShapesMenu.asset",
                DofSpecialShapes.Select(b => Toggle(b.label, DofShapeParam, b.value)));
            var dofShapeMenu = BuildMenu($"{folder}/LensFX_DoFBladesMenu.asset",
                DofBladeChoices.Select(b => Toggle(b.label, DofShapeParam, b.value))
                               .Append(SubMenu("More Shapes", dofMoreShapesMenu)));
            var explosiveMenu = BuildMenu($"{folder}/LensFX_DoFExplosiveMenu.asset", new[]
            {
                Toggle("Explosive Bokeh", DofExplodeParam, 1f),
            }.Concat(Radials("Explosive")).Concat(ResetButtons("Explosive")));
            var dofQualityMenu = BuildMenu($"{folder}/LensFX_DoFQualityMenu.asset",
                Radials("DoF Quality").Append(Toggle("Extended Quality (to 64x)", DofQualityExtParam, 1f)));
            var bokehMenu = BuildMenu($"{folder}/LensFX_BokehMenu.asset", new[]
            {
                SubMenu("Bokeh Shape", dofShapeMenu),
            }.Concat(Radials("Bokeh")).Append(SubMenu("Quality", dofQualityMenu)).Concat(ResetButtons("Bokeh"))
             .Append(SubMenu("Explosive Bokeh", explosiveMenu)));
            var afPointMenu = BuildMenu($"{folder}/LensFX_AFPointMenu.asset",
                Radials("AF Point").Append(Toggle("Area Autofocus", DofAFAreaParam, 1f)));
            var tiltMenu = BuildMenu($"{folder}/LensFX_DoFTiltMenu.asset", new[]
            {
                Toggle("Tilt-Shift", TiltShiftParam, 1f),
            }.Concat(Radials("Tilt")).Concat(ResetButtons("Tilt")));
            var dofMenu = BuildMenu($"{folder}/LensFX_FocusMenu.asset", new[]
            {
                Toggle("Depth of Field", DofParam, 1f),
                Toggle("Autofocus", DofAFParam, 1f),
            }.Concat(Radials("DoF"))
             .Append(SubMenu("AF Point", afPointMenu))
             .Append(SubMenu("Bokeh", bokehMenu))
             .Append(Toggle("Show Focus", DofViewParam, 1f))
             .Append(SubMenu("Tilt-Shift", tiltMenu))
             .Concat(ResetButtons("DoF")));
            var lensMenu = BuildMenu($"{folder}/LensFX_LensMenu.asset",
                Radials("Lens").Concat(ResetButtons("Lens")).Append(SubMenu("Focus & Bokeh", dofMenu)));
            var flareColorMenu = BuildMenu($"{folder}/LensFX_FlareColorMenu.asset",
                Radials("Flare Color").Concat(ResetButtons("Flare Color")));
            var flareShapeMenu = BuildMenu($"{folder}/LensFX_FlareShapeMenu.asset",
                FlareShapes.Select(f => Toggle(f.label, FlareShapeParam, f.value)).Concat(Radials("Flare Shape")));
            var flareMenu = BuildMenu($"{folder}/LensFX_FlareMenu.asset", new[]
            {
                Toggle("Anamorphic Flare", FlareParam, 1f),
            }.Concat(Radials("Flare"))
             .Append(SubMenu("Shape", flareShapeMenu))
             .Append(SubMenu("Flare Color", flareColorMenu))
             .Append(Toggle("Neutral Color", FlareNeutralParam, 1f))
             .Concat(ResetButtons("Flare")));
            var bloomMenu = BuildMenu($"{folder}/LensFX_BloomMenu.asset",
                new[] { Toggle("Bloom", BloomParam, 1f) }.Concat(Radials("Bloom")).Concat(ResetButtons("Bloom")).Append(SubMenu("Anamorphic Flare", flareMenu)));
            // White Balance: Temperature + Tint dials, then the Kelvin presets (Neutral = reset)
            var wbMenu = BuildMenu($"{folder}/LensFX_WhiteBalanceMenu.asset",
                Radials("White Balance").Concat(ResetButtons("White Balance")));
            var toneMenu = BuildMenu($"{folder}/LensFX_ToneMenu.asset",
                Radials("Tone").Concat(ResetButtons("Tone")));
            var aeMeterMenu = BuildMenu($"{folder}/LensFX_AEMeteringMenu.asset",
                AEMeterChoices.Select(c => Toggle(c.label, AEMeterParam, c.value)));
            var aeSubjMenu = BuildMenu($"{folder}/LensFX_AEMeterSubjectMenu.asset",
                AEMeterSubjChoices.Select(c => Toggle(c.label, AEMeterSubjParam, c.value)));
            var aeMatrixMenu = BuildMenu($"{folder}/LensFX_AEDepthMatrixMenu.asset",
                new[] { SubMenu("Meter Subject", aeSubjMenu) }.Concat(Radials("AE Matrix"))
                    .Append(Toggle("Show AE Map", AEMapParam, 1f)));
            var aeLimitsMenu = BuildMenu($"{folder}/LensFX_AELimitsMenu.asset", Radials("AE Limits"));
            var aeMenu = BuildMenu($"{folder}/LensFX_AutoExposureMenu.asset", new[]
            {
                Toggle("Auto Exposure", AEParam, 1f),
            }.Concat(Radials("AE Comp")).Concat(new[]
            {
                Toggle("AE Lock", AELockParam, 1f),
                SubMenu("Metering", aeMeterMenu),
                SubMenu("Depth Matrix", aeMatrixMenu),
                SubMenu("Limits", aeLimitsMenu),
            }).Concat(ResetButtons("Auto Exposure")));
            var colorMenu = BuildMenu($"{folder}/LensFX_ColorMenu.asset",
                Radials("Color").Append(SubMenu("Tone", toneMenu)).Append(SubMenu("White Balance", wbMenu))
                                .Append(SubMenu("Auto Exposure", aeMenu))
                                .Concat(ResetButtons("Color")));
            var aoMethodMenu = BuildMenu($"{folder}/LensFX_AOMethodMenu.asset",
                AOMethods.Select(m => Toggle(m.label, AOMethodParam, m.value)));
            // Quality (1x-64x, log; stops at 8x unless Extended Quality is on), Smoothing, and the
            // two dials only GTAO Hybrid / RMAO / Cone RMAO use
            var aoSettingsMenu = BuildMenu($"{folder}/LensFX_AOSettingsMenu.asset",
                Radials("AO Settings").Take(1)
                    .Append(Toggle("Extended Quality (to 64x)", AOQualityExtParam, 1f))
                    .Concat(Radials("AO Settings").Skip(1))
                    .Append(Toggle("Show AO Only", AOViewParam, 1f)));      // moved here for Reflections
            var ssrSettingsMenu = BuildMenu($"{folder}/LensFX_ReflectionsSettingsMenu.asset",
                Radials("SSR Settings")                               // Quality, Max Distance
                    .Concat(SSRShareChoices.Select(c => Toggle(c.label, SSRShareParam, c.value)))
                    .Append(Toggle("Show Reflections Only", SSRViewParam, 1f)));
            var ssrMenu = BuildMenu($"{folder}/LensFX_ReflectionsMenu.asset", new[]
            {
                Toggle("Reflections", SSRParam, 1f),
            }.Concat(Radials("Reflections").Take(2))                  // Strength, Roughness
             .Append(Toggle("Floor Only", SSRFloorParam, 1f))
             .Append(Toggle("Use Stochastic SSR", SSRStochParam, 1f))
             .Concat(Radials("Reflections").Skip(2))                  // Probe Fill
             .Append(SubMenu("Settings", ssrSettingsMenu))
             .Concat(ResetButtons("Reflections")));
            var aoMenu = BuildMenu($"{folder}/LensFX_AOMenu.asset", new[]
            {
                Toggle("Ambient Occlusion", AOParam, 1f),
            }.Concat(Radials("Ambient Occlusion"))
             .Append(SubMenu("Method", aoMethodMenu))
             .Append(SubMenu("Settings", aoSettingsMenu))
             .Append(SubMenu("Screen Space Reflections", ssrMenu))
             .Concat(ResetButtons("Ambient Occlusion")));

            AssetDatabase.DeleteAsset($"{folder}/LensFX_CityLightsMenu.asset");   // renamed: Highlight Recovery
            var hiRecMenu = BuildMenu($"{folder}/LensFX_HighlightRecoveryMenu.asset", new[]
            {
                Toggle("Highlight Recovery", HiRecParam, 1f),
            }.Concat(Radials("Highlight Recovery")));         // Keep Highlights, Light Spacing, Light Boost
            var barTiltMenu = BuildMenu($"{folder}/LensFX_BarTiltMenu.asset",
                Radials("Bar Tilt").Take(1)                   // Bar Tilt
                 .Append(Toggle("White Letterboxing", BarWhiteParam, 1f))
                 .Append(Toggle("Tilt Wobble", WobbleParam, 1f))
                 .Concat(Radials("Bar Tilt").Skip(1)));       // Wobble Speed
            var maskDistanceMenu = BuildMenu($"{folder}/LensFX_MaskDistanceMenu.asset",
                Radials("Mask Distance").Take(1)              // Background Distance
                 .Append(Toggle("Follow Autofocus", PopFollowParam, 1f))
                 .Concat(Radials("Mask Distance").Skip(1)));  // Distance Behind Subject
            var backdropControls = new List<VRCExpressionsMenu.Control> { Toggle("Backdrop", BackdropParam, 1f) };
            var pictureMenu = BuildBackdropPictureMenu(folder, backdrops);
            if (pictureMenu != null) backdropControls.Add(SubMenu("Picture", pictureMenu));
            backdropControls.Add(SubMenu("Distance", maskDistanceMenu));     // the same split as the Background Mask
            backdropControls.Add(Toggle("Blur With Depth of Field", BackdropBlurParam, 1f));
            backdropControls.Add(Toggle("Hide My Avatar", HideParam, 1f));
            var backdropMenu = BuildMenu($"{folder}/LensFX_BackdropMenu.asset", backdropControls);
            var popMenu = BuildMenu($"{folder}/LensFX_PopOutMenu.asset", new[]
            {
                Toggle("Background Mask", PopDepthParam, 1f),
                SubMenu("Distance", maskDistanceMenu),
            }.Concat(Radials("Background Mask"))              // Background Exposure
             .Append(Toggle("Pop-Out Over Bars (GTA)", PopOutParam, 1f))
             .Append(SubMenu("Highlight Recovery", hiRecMenu))
             .Append(SubMenu("Bar Tilt", barTiltMenu))
             .Concat(ResetButtons("Background Mask"))
             .Append(SubMenu("Backdrop", backdropMenu)));      // 8: the menu's limit

            var sideMenu = BuildMenu($"{folder}/LensFX_BeforeAfterMenu.asset", new[]
            {
                Toggle("Before / After", SideParam, 1f),
                Toggle("Divider Line", SideLineParam, 1f),
                Toggle("Labels", SideLabelsParam, 1f),
            });
            var meterMenu = BuildMenu($"{folder}/LensFX_MeteringMenu.asset", new[]
            {
                Toggle("ARRI False Color", FalseColorParam, 0.5f),     // same parameter, so the two
                Toggle("Rainbow False Color", FalseColorParam, 1f),    // false colors are exclusive
                Toggle("Highlight Zebras", ZebraHighParam, 1f),
            }.Concat(Radials("Zebra High"))
             .Append(Toggle("Shadow Zebras", ZebraLowParam, 1f))
             .Concat(Radials("Zebra Low"))
             .Concat(Radials("Metering"))
             .Append(SubMenu("Before / After", sideMenu)));    // 8: the menu's limit

            var vignetteMenu = BuildMenu($"{folder}/LensFX_VignetteMenu.asset",
                Radials("Vignette").Append(SubMenu("Style", styleMenu)));

            var mainMenu = BuildMenu($"{folder}/LensFX_Menu.asset", new[]
            {
                SubMenu("Aspect Ratio", aspectMenu),
                SubMenu("Lens", lensMenu),
                SubMenu("Bloom & Flare", bloomMenu),
                SubMenu("Color", colorMenu),
                SubMenu("Vignette", vignetteMenu),
                SubMenu("AO & Reflections", aoMenu),
                SubMenu("Background Mask", popMenu),
                SubMenu("Metering", meterMenu),
            });

            // Root menu: replace any earlier LensFX entries with one submenu, same position
            Undo.RecordObject(rootMenu, "Install LensFX");
            int insertAt = rootMenu.controls.FindIndex(IsLensFXEntry);
            rootMenu.controls.RemoveAll(IsLensFXEntry);
            string menuNote;
            if (rootMenu.controls.Count >= VRCExpressionsMenu.MAX_CONTROLS)
            {
                menuNote = "Your root menu is full (8 items), so the LensFX submenu wasn't added.\n" +
                           $"Add a SubMenu control pointing to:\n{folder}/LensFX_Menu.asset";
            }
            else
            {
                var entry = SubMenu(MenuLabel, mainMenu);
                if (insertAt >= 0 && insertAt <= rootMenu.controls.Count) rootMenu.controls.Insert(insertAt, entry);
                else rootMenu.controls.Add(entry);
                menuNote = $"\"{MenuLabel}\" submenu is in your Action Menu.";
            }
            EditorUtility.SetDirty(rootMenu);

            Undo.CollapseUndoOperations(undoGroup);
            AssetDatabase.SaveAssets();

            // Check every saved menu has its buttons; refill and save again any that came out
            // short (up to 3 passes), then report what's actually there
            int CountAt(string assetPath)
            {
                var m = AssetDatabase.LoadAssetAtPath<VRCExpressionsMenu>(assetPath);
                return m != null && m.controls != null ? m.controls.Count : 0;
            }
            var repaired = new HashSet<string>();
            for (int pass = 0; pass < 3; pass++)
            {
                var bad = BuiltMenus.Where(b => CountAt(b.path) != b.controls.Count).ToList();
                if (bad.Count == 0) break;
                foreach (var b in bad)
                {
                    var m = AssetDatabase.LoadAssetAtPath<VRCExpressionsMenu>(b.path);
                    if (m == null) continue;
                    m.controls = new List<VRCExpressionsMenu.Control>(b.controls);
                    EditorUtility.SetDirty(m);
                    repaired.Add(b.path);
                }
                AssetDatabase.SaveAssets();
            }

            string Nice(string assetPath) => Path.GetFileNameWithoutExtension(assetPath)
                .Replace("LensFX_", "").Replace("Menu", "") is var n && n.Length > 0 ? n : "LensFX";
            var report = string.Join("\n", BuiltMenus.Select(b =>
            {
                int got = CountAt(b.path);
                string tag = got == b.controls.Count ? "OK " : "!! ";
                string fix = repaired.Contains(b.path) && got == b.controls.Count ? "  (repaired)" : "";
                return $"   {tag}{Nice(b.path)}: {got} of {b.controls.Count}{fix}";
            }));
            bool allOk = BuiltMenus.All(b => CountAt(b.path) == b.controls.Count);
            if (!allOk || repaired.Count > 0) Debug.LogWarning("[LensFX] Menu check:\n" + report);

            // Same check for the animation clips: every clip must actually contain its curves
            var clipGuids = AssetDatabase.FindAssets("t:AnimationClip", new[] { clipFolder });
            int clipTotal = clipGuids.Length;
            int clipOk = clipGuids.Select(g => AssetDatabase.LoadAssetAtPath<AnimationClip>(AssetDatabase.GUIDToAssetPath(g)))
                                  .Count(c => c != null && AnimationUtility.GetCurveBindings(c).Length > 0);
            bool clipsOk = clipTotal > 0 && clipOk == clipTotal;
            if (!clipsOk) Debug.LogWarning($"[LensFX] Only {clipOk} of {clipTotal} clips in {clipFolder} have curves.");
            report += $"\n   {(clipsOk ? "OK " : "!! ")}Animation clips: {clipOk} of {clipTotal}";
            allOk &= clipsOk;

            return new InstallResult
            {
                Lens = lens,
                StencilNote = stencilNote,
                Message =
                    $"Installed on \"{avatar.gameObject.name}\".\n\n" +
                    $"• Lens object: {path} (off in scene, on only for you{localNote})\n" +
                    $"• {menuNote}\n" +
                    $"• {backdropNote}\n" +
                    (stencilNote != null ? $"• {stencilNote}\n" : "") + "\n" +
                    $"Check:\n{report}\n\n" +
                    (allOk ? "Upload the avatar, open the VRChat camera, and use Action Menu > LensFX."
                           : "Something is missing (marked !!) - please send a screenshot of this message."),
            };
        }

        // ------------------------------------------------------------------ menu helpers

        static IEnumerable<VRCExpressionsMenu.Control> Radials(string menu) =>
            DrivenProps.Where(d => d.menu == menu).Select(d => new VRCExpressionsMenu.Control
            {
                name = d.label,
                type = VRCExpressionsMenu.Control.ControlType.RadialPuppet,
                parameter = new VRCExpressionsMenu.Control.Parameter { name = "" },
                subParameters = new[] { new VRCExpressionsMenu.Control.Parameter { name = d.param } },
            });

        static IEnumerable<VRCExpressionsMenu.Control> ResetButtons(string menu) =>
            Resets.Where(r => r.menu == menu).Select(r => new VRCExpressionsMenu.Control
            {
                name = r.label,
                type = VRCExpressionsMenu.Control.ControlType.Button,
                parameter = new VRCExpressionsMenu.Control.Parameter { name = ResetParam },
                value = r.id,
            });

        static VRCExpressionsMenu.Control Toggle(string label, string param, float value) =>
            new VRCExpressionsMenu.Control
            {
                name = label,
                type = VRCExpressionsMenu.Control.ControlType.Toggle,
                parameter = new VRCExpressionsMenu.Control.Parameter { name = param },
                value = value,
            };

        static VRCExpressionsMenu.Control SubMenu(string label, VRCExpressionsMenu menu) =>
            new VRCExpressionsMenu.Control
            {
                name = label,
                type = VRCExpressionsMenu.Control.ControlType.SubMenu,
                parameter = new VRCExpressionsMenu.Control.Parameter { name = "" },
                subMenu = menu,
            };

        // Every menu this install built, with the buttons it should have (for the final check)
        static readonly List<(string path, List<VRCExpressionsMenu.Control> controls)> BuiltMenus =
            new List<(string, List<VRCExpressionsMenu.Control>)>();

        static VRCExpressionsMenu BuildMenu(string assetPath, IEnumerable<VRCExpressionsMenu.Control> controls)
        {
            // Build the complete list first. A brand-new menu file gets its buttons BEFORE it's
            // written to disk (a first-time install could otherwise save the first menu empty);
            // an existing one is swapped over in a single assignment.
            var list = controls.Take(VRCExpressionsMenu.MAX_CONTROLS).ToList();
            var menu = AssetDatabase.LoadAssetAtPath<VRCExpressionsMenu>(assetPath);
            if (menu == null)
            {
                menu = ScriptableObject.CreateInstance<VRCExpressionsMenu>();
                menu.controls = list;
                AssetDatabase.CreateAsset(menu, assetPath);
            }
            else
            {
                Undo.RecordObject(menu, "Install LensFX");
                menu.controls = list;
            }
            EditorUtility.SetDirty(menu);
            BuiltMenus.Add((assetPath, list));
            return menu;
        }

        // ------------------------------------------------------------------ remove

        static void Remove(GameObject selected)
        {
            var avatar = selected != null ? selected.GetComponentInParent<VRCAvatarDescriptor>(true) : null;
            if (avatar == null) { Fail("Select your avatar (or anything inside it) first."); return; }

            if (!EditorUtility.DisplayDialog("LensFX",
                    $"Remove LensFX from \"{avatar.gameObject.name}\"?\n\n" +
                    "This removes the LensFX object, its FX layers, its LensFX/... parameters and the " +
                    "LensFX menu entry, and restores any stencil settings an older LensFX changed on your " +
                    "Poiyomi materials. IsLocal is left alone. You can undo with Ctrl+Z.",
                    "Remove", "Cancel"))
                return;

            Undo.SetCurrentGroupName("Remove LensFX");
            int undoGroup = Undo.GetCurrentGroup();
            var problems = new List<string>();

            // Each step runs on its own, so one failure can't stop the rest
            void Step(string what, Action action)
            {
                try { action(); }
                catch (Exception e)
                {
                    Debug.LogException(e);
                    problems.Add($"{what}: {e.Message}");
                }
            }

            Step("LensFX object", () =>
            {
                var lens = FindLensObject(avatar);
                if (lens == null) return;
                var go = lens.gameObject;
                if (PrefabUtility.IsPartOfPrefabInstance(go) && !PrefabUtility.IsAddedGameObjectOverride(go))
                {
                    // Saved into the avatar's prefab: can't delete from the instance, so just disable it
                    Undo.RecordObject(go, "Remove LensFX");
                    go.SetActive(false);
                    problems.Add("LensFX object is part of your avatar's prefab, so it was only disabled. " +
                                 "Delete it from the prefab (or unpack the prefab) to remove it fully.");
                }
                else
                {
                    Undo.DestroyObjectImmediate(go);
                }
            });

            Step("Gray card", () =>
            {
                foreach (var t in avatar.GetComponentsInChildren<Transform>(true).Where(t => t.name == CardName).ToList())
                    if (!RemoveObject(t.gameObject, "Remove LensFX"))
                        problems.Add("The LensFX Gray Card object is part of your avatar's prefab, so it was only disabled. " +
                                     "Delete it from the prefab (or unpack the prefab) to remove it fully.");
            });

            Step("Focus light", () =>
            {
                foreach (var t in avatar.GetComponentsInChildren<Transform>(true).Where(t => t.name == FocusLightName).ToList())
                    if (!RemoveObject(t.gameObject, "Remove LensFX"))
                        problems.Add("The LensFX Focus Light object is part of your avatar's prefab, so it was only disabled. " +
                                     "Delete it from the prefab (or unpack the prefab) to remove it fully.");
            });

            Step("FX layers and parameters", () =>
            {
                var fx = GetFX(avatar);
                if (fx == null) return;
                Undo.RecordObject(fx, "Remove LensFX");
                RemoveLensFXLayers(fx);
                int pi;
                while ((pi = Array.FindIndex(fx.parameters, p => p.name != null && p.name.StartsWith(ParamPrefix))) >= 0)
                    fx.RemoveParameter(pi);
                EditorUtility.SetDirty(fx);
            });

            Step("Expression parameters", () =>
            {
                var ep = avatar.expressionParameters;
                if (ep == null || ep.parameters == null) return;
                Undo.RecordObject(ep, "Remove LensFX");
                ep.parameters = ep.parameters
                    .Where(p => p == null || p.name == null || !p.name.StartsWith(ParamPrefix)).ToArray();
                EditorUtility.SetDirty(ep);
            });

            int restored = 0;
            Step("Poiyomi stencil settings", () => restored = RestorePoiyomiStencil(avatar, out _));

            int menuEntriesRemoved = 0;
            Step("Menu entry", () =>
            {
                var menu = avatar.expressionsMenu;
                if (menu == null) return;
                Undo.RecordObject(menu, "Remove LensFX");
                menuEntriesRemoved = menu.controls.RemoveAll(IsLensFXEntry);
                EditorUtility.SetDirty(menu);
            });

            Undo.CollapseUndoOperations(undoGroup);
            AssetDatabase.SaveAssets();
            EditorUtility.DisplayDialog("LensFX",
                $"Removed from \"{avatar.gameObject.name}\".\n" +
                $"Menu entries removed from your root menu: {menuEntriesRemoved}\n" +
                $"Materials with stencil settings restored: {restored}\n\n" +
                (problems.Count > 0 ? "Problems:\n• " + string.Join("\n• ", problems) + "\n\n" : "") +
                $"Generated clips and menus are still in {GeneratedFolder} - delete that folder if you don't need it.",
                "OK");
        }

        // ------------------------------------------------------------------ pieces

        static GameObject BuildLensObject(VRCAvatarDescriptor avatar, Material mat)
        {
            var anim = avatar.GetComponent<Animator>();
            Transform head = anim != null && anim.isHuman ? anim.GetBoneTransform(HumanBodyBones.Head) : null;
            Transform parent = head != null ? head : avatar.transform;

            var existing = FindLensObject(avatar);
            GameObject go;
            if (existing != null)
            {
                go = existing.gameObject;
            }
            else
            {
                go = new GameObject(ObjectName);
                Undo.RegisterCreatedObjectUndo(go, "Install LensFX");
                Undo.SetTransformParent(go.transform, parent, "Install LensFX");
            }

            Undo.RecordObject(go.transform, "Install LensFX");
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;

            // A MeshRenderer (e.g. from a hand-made quad) can't coexist with a SkinnedMeshRenderer
            foreach (var col in go.GetComponents<Collider>()) Undo.DestroyObjectImmediate(col);
            var mr = go.GetComponent<MeshRenderer>();
            if (mr != null) Undo.DestroyObjectImmediate(mr);
            var mf = go.GetComponent<MeshFilter>();
            if (mf != null) Undo.DestroyObjectImmediate(mf);

            var smr = go.GetComponent<SkinnedMeshRenderer>();
            if (smr == null) smr = Undo.AddComponent<SkinnedMeshRenderer>(go);

            Undo.RecordObject(smr, "Install LensFX");
            smr.sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            smr.sharedMaterials = new[] { mat };
            smr.rootBone = go.transform.parent != null ? go.transform.parent : parent;
            // Huge bounds so the handheld camera never culls it, wherever it points
            smr.localBounds = new Bounds(Vector3.zero, Vector3.one * 2000f);
            smr.updateWhenOffscreen = false;
            smr.shadowCastingMode = ShadowCastingMode.Off;
            smr.receiveShadows = false;
            smr.lightProbeUsage = LightProbeUsage.Off;
            // Blend Probes: unity_SpecCube0 is the world's reflection probe where the avatar stands
            // (Off would give only the skybox). Reflections (Probe Fill) read it.
            smr.reflectionProbeUsage = ReflectionProbeUsage.BlendProbes;
            smr.skinnedMotionVectors = false;
            EditorUtility.SetDirty(smr);

            // Off in the scene = off for every remote viewer; the IsLocal layer turns it on for you
            Undo.RecordObject(go, "Install LensFX");
            go.SetActive(false);
            EditorUtility.SetDirty(go);
            return go;
        }

        // Which package is installed, readable in the Hierarchy: an empty, inactive child of the
        // LensFX object named "LensFX Build N - date - fingerprint". Tagged EditorOnly, so it
        // isn't uploaded. Replaced on every install.
        static void BuildMarker(GameObject lens)
        {
            for (int i = lens.transform.childCount - 1; i >= 0; i--)
            {
                var c = lens.transform.GetChild(i).gameObject;
                if (c.name.StartsWith("LensFX Build", StringComparison.Ordinal) || c.name == "LensFX dev")
                    Undo.DestroyObjectImmediate(c);
            }
            var go = new GameObject("LensFX " + BuildId);
            Undo.RegisterCreatedObjectUndo(go, "Install LensFX");
            Undo.SetTransformParent(go.transform, lens.transform, "Install LensFX");
            go.transform.localPosition = Vector3.zero;
            go.tag = "EditorOnly";
            go.SetActive(false);
            EditorUtility.SetDirty(go);
            Debug.Log("LensFX: installed " + BuildId);
        }

        // Tiny directional light with shadows: in Unity's built-in pipeline this makes the camera
        // render a depth texture. It sits under the LensFX object (only on for you) and is only
        // enabled while the Background Mask or Ambient Occlusion is on. Its culling mask is a reserved layer nothing
        // uses, so it doesn't light anything.
        static GameObject BuildDepthLight(GameObject lens)
        {
            var t = lens.transform.Find(DepthLightName);
            GameObject go;
            if (t != null) go = t.gameObject;
            else
            {
                go = new GameObject(DepthLightName);
                Undo.RegisterCreatedObjectUndo(go, "Install LensFX");
                Undo.SetTransformParent(go.transform, lens.transform, "Install LensFX");
            }
            Undo.RecordObject(go.transform, "Install LensFX");
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);

            var light = go.GetComponent<Light>();
            if (light == null) light = Undo.AddComponent<Light>(go);
            Undo.RecordObject(light, "Install LensFX");
            light.type = LightType.Directional;
            light.color = Color.white;
            light.intensity = 0.001f;
            light.shadows = LightShadows.Hard;
            light.shadowStrength = 1f;
            light.renderMode = LightRenderMode.ForcePixel;  // shadows (and so depth) need a pixel light
            int layer = LayerMask.NameToLayer("reserved2");
            light.cullingMask = 1 << (layer >= 0 ? layer : 19);
            light.enabled = false;                           // Background Mask / Ambient Occlusion turn it on
            EditorUtility.SetDirty(light);
            return go;
        }

        // The gray card for white balance: "LensFX Gray Card", held at your head. It rides on the neck
        // (your own head is shrunk in first person, and the card's size would go with it).
        static GameObject BuildCard(VRCAvatarDescriptor avatar)
        {
            var anim = avatar.GetComponent<Animator>();
            Transform Bone(HumanBodyBones b) => anim != null && anim.isHuman ? anim.GetBoneTransform(b) : null;
            Transform head = Bone(HumanBodyBones.Head), parent = avatar.transform;
            foreach (var b in new[] { HumanBodyBones.Neck, HumanBodyBones.UpperChest, HumanBodyBones.Chest, HumanBodyBones.Spine })
                if (Bone(b) != null) { parent = Bone(b); break; }

            // Builds 98 and 99 had a holder with a constraint here (the card could be dropped)
            GameObject go = null;
            foreach (var t in avatar.GetComponentsInChildren<Transform>(true).Where(t => t.name == CardName).ToList())
            {
                if (go == null && t.parent == parent && t.GetComponent<MeshRenderer>() != null) go = t.gameObject;
                else RemoveObject(t.gameObject, "Install LensFX");
            }
            if (go == null)
            {
                go = new GameObject(CardName);
                Undo.RegisterCreatedObjectUndo(go, "Install LensFX");
                Undo.SetTransformParent(go.transform, parent, "Install LensFX");
            }

            float eye = Mathf.Max(avatar.ViewPosition.y, 0.1f), size = 0.22f * eye / 1.6f;
            var ps = parent.lossyScale;
            Undo.RecordObject(go.transform, "Install LensFX");
            go.transform.position = head != null ? head.position : avatar.transform.TransformPoint(new Vector3(0f, eye, 0f));
            go.transform.rotation = avatar.transform.rotation;
            go.transform.localScale = Vector3.one * (size / Mathf.Max(Mathf.Abs(ps.x), 1e-4f));

            var mf = go.GetComponent<MeshFilter>();
            if (mf == null) mf = Undo.AddComponent<MeshFilter>(go);
            Undo.RecordObject(mf, "Install LensFX");
            mf.sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            var mr = go.GetComponent<MeshRenderer>();
            if (mr == null) mr = Undo.AddComponent<MeshRenderer>(go);
            Undo.RecordObject(mr, "Install LensFX");
            mr.sharedMaterials = new[] { GetOrCreateCardMaterial() };
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.receiveShadows = true;
            mr.lightProbeUsage = LightProbeUsage.BlendProbes;       // the world's light where the card is
            mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
            mr.probeAnchor = null;
            mr.allowOcclusionWhenDynamic = false;
            EditorUtility.SetDirty(mr);

            Undo.RecordObject(go, "Install LensFX");
            go.SetActive(false);                                    // on only for you (IsLocal layer)
            EditorUtility.SetDirty(go);
            return go;
        }

        // The private light for Auto WB at Focus: "LensFX Focus Light", under the avatar itself (your own
        // head is shrunk in first person). Constraints to a prefab that isn't in the scene hold it at the
        // world's centre, unturned and at full size; inside it, the light and what it points at are
        // moved from there. parts: the aim's x, y, z objects, the light's x, y, z objects, the light.
        static GameObject BuildFocusLight(VRCAvatarDescriptor avatar, out Transform[] parts)
        {
            foreach (var t in avatar.GetComponentsInChildren<Transform>(true).Where(t => t.name == FocusLightName).ToList())
                if (!RemoveObject(t.gameObject, "Install LensFX")) t.gameObject.name = FocusLightName + " (old)";

            var world = AssetDatabase.LoadAssetAtPath<GameObject>(WorldPrefabPath);
            if (world == null)
            {
                EnsureFolder(RootFolder);
                var temp = new GameObject("LensFX World");
                world = PrefabUtility.SaveAsPrefabAsset(temp, WorldPrefabPath);
                UnityEngine.Object.DestroyImmediate(temp);
            }

            var go = new GameObject(FocusLightName);
            Undo.RegisterCreatedObjectUndo(go, "Install LensFX");
            Undo.SetTransformParent(go.transform, avatar.transform, "Install LensFX");
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            Transform Inside(Transform parent, string name)
            {
                var t = new GameObject(name).transform;
                t.SetParent(parent, false);
                return t;
            }
            parts = new Transform[7];
            for (int k = 0; k < 6; k++)
                parts[k] = Inside(k % 3 == 0 ? go.transform : parts[k - 1], (k < 3 ? "Aim " : "Light ") + "XYZ"[k % 3]);
            parts[6] = Inside(parts[5], "Light");

            var place = go.AddComponent<VRCParentConstraint>();
            place.Sources.Add(new VRCConstraintSource(world.transform, 1f, Vector3.zero, Vector3.zero));
            place.Locked = true;
            place.IsActive = true;
            var size = go.AddComponent<VRCScaleConstraint>();
            size.Sources.Add(new VRCConstraintSource(world.transform, 1f, Vector3.zero, Vector3.zero));
            size.Locked = true;
            size.IsActive = true;
            var turn = parts[6].gameObject.AddComponent<VRCLookAtConstraint>();
            turn.Sources.Add(new VRCConstraintSource(parts[2], 1f, Vector3.zero, Vector3.zero));
            turn.Locked = true;
            turn.IsActive = true;

            var light = parts[6].gameObject.AddComponent<Light>();
            light.type = LightType.Spot;
            light.color = Color.white;
            light.intensity = 0f;
            light.range = 10f;
            light.spotAngle = 80f;
            light.bounceIntensity = 0f;
            light.shadows = LightShadows.None;
            light.renderMode = LightRenderMode.ForcePixel;          // else some shaders would skip it
            light.cullingMask = ~((1 << 5) | (1 << 12));            // everything but UI and menus
            light.enabled = false;                                  // the app's level switches it on

            go.SetActive(false);                                    // on only for you (IsLocal layer)
            EditorUtility.SetDirty(go);
            return go;
        }

        // Deletes an object; one saved into the avatar's prefab can only be switched off (then false)
        static bool RemoveObject(GameObject go, string undo)
        {
            if (PrefabUtility.IsPartOfPrefabInstance(go) && !PrefabUtility.IsAddedGameObjectOverride(go))
            {
                Undo.RecordObject(go, undo);
                go.SetActive(false);
                return false;
            }
            Undo.DestroyObjectImmediate(go);
            return true;
        }

        static Material GetOrCreateCardMaterial()
        {
            string p = AssetDatabase.GUIDToAssetPath(CardShaderGuid);
            var shader = string.IsNullOrEmpty(p) ? null : AssetDatabase.LoadAssetAtPath<Shader>(p);
            if (shader == null) shader = Shader.Find(CardShaderName);
            if (shader == null) throw new InvalidOperationException(
                $"Couldn't find the shader \"{CardShaderName}\". Re-import the LensFX package.");
            var mat = AssetDatabase.LoadAssetAtPath<Material>(CardMaterialPath);
            if (mat == null)
            {
                EnsureFolder(RootFolder);
                mat = new Material(shader) { name = "LensFX_GrayCard" };
                AssetDatabase.CreateAsset(mat, CardMaterialPath);
            }
            if (mat.shader != shader) mat.shader = shader;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        static bool IsLocked(Material m) =>
            m.shader != null && (m.shader.name.StartsWith("Hidden/Locked", StringComparison.OrdinalIgnoreCase) ||
                                 m.shader.name.IndexOf("/Locked/", StringComparison.OrdinalIgnoreCase) >= 0);

        // Stencil properties on a material, found by name pattern (works for main and outline stencils)
        static List<(string name, bool isInt)> StencilProps(Material m)
        {
            var list = new List<(string, bool)>();
            var sh = m.shader;
            for (int i = 0; i < sh.GetPropertyCount(); i++)
            {
                string n = sh.GetPropertyName(i);
                if (n.IndexOf("Stencil", StringComparison.OrdinalIgnoreCase) < 0) continue;
                var type = sh.GetPropertyType(i);
                if (type != UnityEngine.Rendering.ShaderPropertyType.Float &&
                    type != UnityEngine.Rendering.ShaderPropertyType.Range &&
                    type != UnityEngine.Rendering.ShaderPropertyType.Int) continue;
                list.Add((n, type == UnityEngine.Rendering.ShaderPropertyType.Int));
            }
            return list;
        }

        static void SetNum(Material m, string n, bool isInt, float v)
        {
            if (isInt) m.SetInteger(n, Mathf.RoundToInt(v)); else m.SetFloat(n, v);
        }

        // Puts back the stencil values the old "Avatars Over Bars" option backed up. Locked materials
        // are skipped (their values are baked in); unlock them and run Install/Remove again.
        static int RestorePoiyomiStencil(VRCAvatarDescriptor avatar, out int lockedLeft)
        {
            int restored = 0;
            lockedLeft = 0;
            var all = avatar.GetComponentsInChildren<Renderer>(true)
                            .SelectMany(r => r.sharedMaterials).Where(m => m != null).Distinct();
            foreach (var m in all)
            {
                string backup = m.GetTag(StencilBackupTag, false, "");
                if (string.IsNullOrEmpty(backup)) continue;
                if (IsLocked(m)) { lockedLeft++; continue; }
                var props = StencilProps(m).ToDictionary(p => p.name, p => p.isInt);
                Undo.RecordObject(m, "Remove LensFX");
                foreach (var pair in backup.Split(';'))
                {
                    int eq = pair.IndexOf('=');
                    if (eq <= 0) continue;
                    string n = pair.Substring(0, eq);
                    if (!props.TryGetValue(n, out bool isInt)) continue;
                    if (float.TryParse(pair.Substring(eq + 1), System.Globalization.NumberStyles.Float,
                                       System.Globalization.CultureInfo.InvariantCulture, out float v))
                        SetNum(m, n, isInt, v);
                }
                m.SetOverrideTag(StencilBackupTag, "");
                EditorUtility.SetDirty(m);
                restored++;
            }
            return restored;
        }

        static Transform FindLensObject(VRCAvatarDescriptor avatar) =>
            avatar.GetComponentsInChildren<Transform>(true)
                  .FirstOrDefault(t => t != avatar.transform && t.name == ObjectName);

        static Shader LoadShader()
        {
            string p = AssetDatabase.GUIDToAssetPath(ShaderGuid);
            var shader = string.IsNullOrEmpty(p) ? null : AssetDatabase.LoadAssetAtPath<Shader>(p);
            return shader != null ? shader : Shader.Find(ShaderName);
        }

        static Material GetOrCreateMaterial(Shader shader)
        {
            var mat = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            if (mat == null)
            {
                EnsureFolder(RootFolder);
                mat = new Material(shader) { name = "LensFX_Mat" };
                AssetDatabase.CreateAsset(mat, MaterialPath);
            }
            Undo.RecordObject(mat, "Install LensFX");
            if (mat.shader != shader) mat.shader = shader;
            mat.SetFloat("_Enabled", 1f);
            mat.SetFloat("_Letterbox", 1f);
            mat.SetFloat("_UsePresets", 1f);
            mat.SetFloat("_MaxAspect", MaxAspect);
            mat.SetFloat("_ZeroAspect", ZeroAspect);
            DeleteOldAEMemory();
            EditorUtility.SetDirty(mat);
            return mat;
        }

        // ------------------------------------------------------------------ backdrop pictures

        // "LensFX/BackdropName/03_Beach_-28night-29": the picture's number, then its name with
        // everything but A-Z, a-z and 0-9 as -XX (UTF-8 bytes) and spaces as _, because OSC
        // addresses can't hold most characters. LensFX Controller turns it back.
        static string BackdropNameParam(string name, int index)
        {
            if (name.Length > 40) name = name.Substring(0, 40);
            var sb = new System.Text.StringBuilder(BackdropNamePrefix).Append(index.ToString("00")).Append('_');
            foreach (byte b in System.Text.Encoding.UTF8.GetBytes(name))
            {
                char c = (char)b;
                if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) sb.Append(c);
                else if (c == ' ') sb.Append('_');
                else sb.Append('-').Append(b.ToString("X2"));
            }
            return sb.ToString();
        }

        static readonly string[] PictureTypes =
            { ".png", ".jpg", ".jpeg", ".tga", ".bmp", ".psd", ".tif", ".tiff", ".exr", ".hdr", ".gif", ".webp" };

        static bool IsFront(string file) =>
            Path.GetFileNameWithoutExtension(file).EndsWith(FrontSuffix, StringComparison.OrdinalIgnoreCase);

        // The foreground that goes with a backdrop: the same name with _FG at the end. From the same
        // folder if there is one, else from anywhere in the Backdrops folder. Null = none.
        static string FrontOf(string file, List<string> fronts)
        {
            string want = Path.GetFileNameWithoutExtension(file) + FrontSuffix;
            var fit = fronts.Where(f => string.Equals(Path.GetFileNameWithoutExtension(f), want, StringComparison.OrdinalIgnoreCase)).ToList();
            return fit.FirstOrDefault(f => Path.GetDirectoryName(f) == Path.GetDirectoryName(file)) ?? fit.FirstOrDefault();
        }

        // Packs every picture in the Backdrops folder into one Texture2DArray on the material:
        // 1920 x 1080 each (cropped to fill if it has another shape), BC7. The foregrounds come after
        // all the backdrops, in the same order. Returns the backdrops' names in order, and the
        // numbers of those with a foreground. Skipped when nothing changed since the last time.
        static List<string> PackBackdrops(Material mat, out List<int> withFront, out string note)
        {
            EnsureFolder(BackdropFolder);
            var all = Directory.GetFiles(BackdropFolder, "*", SearchOption.AllDirectories)
                .Select(f => f.Replace('\\', '/'))
                .Where(f => PictureTypes.Contains(Path.GetExtension(f).ToLowerInvariant()))
                .OrderBy(f => Path.GetFileNameWithoutExtension(f), StringComparer.OrdinalIgnoreCase)
                .ThenBy(f => f, StringComparer.Ordinal).ToList();
            var fronts = all.Where(IsFront).ToList();
            var files = all.Where(f => !IsFront(f)).ToList();
            var alone = fronts.Where(f => !files.Any(b => FrontOf(b, fronts) == f)).ToList();
            int extra = Mathf.Max(0, files.Count - MaxBackdrops);
            files = files.Take(MaxBackdrops).ToList();
            var front = files.Select(f => FrontOf(f, fronts)).ToList();        // null = none

            string stamp = files.Count == 0 ? "" : Hash128.Compute("1|" + string.Join("|", files.Concat(front.Where(f => f != null)).Select(f =>
            {
                var info = new FileInfo(f);
                return $"{f}:{info.Length}:{info.LastWriteTimeUtc.Ticks}";
            }))).ToString();
            var packed = AssetDatabase.LoadAssetAtPath<Texture2DArray>(BackdropAsset);
            string old = mat.GetTag(BackdropTag, false, "");
            // The tag: "stamp;numbers of the files that couldn't be read;the same for the foregrounds"
            // (the last part only if there are foregrounds)
            string[] had = old.Split(';');
            HashSet<int> bad = new HashSet<int>(), badFront = new HashSet<int>();
            // The files (by number) whose foreground gets used: a backdrop that can't be read has none
            List<int> Used() => Enumerable.Range(0, files.Count).Where(i => front[i] != null && !bad.Contains(i) && !badFront.Contains(i)).ToList();
            if (files.Count > 0 && packed != null && had.Length >= 2 && had[0] == stamp)
            {
                foreach (var n in had[1].Split(',')) if (int.TryParse(n, out int k)) bad.Add(k);
                if (had.Length > 2) foreach (var n in had[2].Split(',')) if (int.TryParse(n, out int k)) badFront.Add(k);
                if (packed.depth != files.Count - bad.Count + Used().Count) packed = null;
            }
            else packed = null;

            if (packed == null)
            {
                bad.Clear();
                badFront.Clear();
                var slices = new List<byte[]>();
                int step = 0, steps = files.Count + front.Count(f => f != null);
                byte[] Slice(string file, bool isFront)
                {
                    EditorUtility.DisplayProgressBar("LensFX", $"Packing backdrop picture {step + 1} of {steps}: " +
                        Path.GetFileName(file), (float)step++ / steps);
                    try { return BackdropSlice(file, isFront); }
                    catch (Exception e) { Debug.LogException(e); return null; }
                }
                try
                {
                    for (int i = 0; i < files.Count; i++)
                    {
                        byte[] slice = Slice(files[i], false);
                        if (slice != null) slices.Add(slice);
                        else bad.Add(i);
                    }
                    foreach (int i in Used())
                    {
                        byte[] slice = Slice(front[i], true);
                        if (slice != null) slices.Add(slice);
                        else badFront.Add(i);
                    }
                    if (slices.Count > 0)
                    {
                        packed = new Texture2DArray(BackdropWidth, BackdropHeight, slices.Count, TextureFormat.BC7, false, false)
                        {
                            name = "LensFX_Backdrops",
                            wrapMode = TextureWrapMode.Clamp,
                            filterMode = FilterMode.Bilinear,
                            anisoLevel = 0,
                        };
                        for (int i = 0; i < slices.Count; i++) packed.SetPixelData(slices[i], 0, i);
                        packed.Apply(false, false);
                        AssetDatabase.CreateAsset(packed, BackdropAsset);     // replaces an older one
                    }
                    else if (AssetDatabase.LoadAssetAtPath<Texture2DArray>(BackdropAsset) != null)
                    {
                        AssetDatabase.DeleteAsset(BackdropAsset);
                    }
                }
                finally { EditorUtility.ClearProgressBar(); }
            }
            var names = files.Where((f, i) => !bad.Contains(i)).Select(Path.GetFileNameWithoutExtension).ToList();
            withFront = Used().Select(i => i - bad.Count(b => b < i)).ToList();      // numbered like names
            mat.SetTexture("_Backdrops", packed);
            mat.SetFloat("_BackdropCount", names.Count);
            mat.SetFloat("_BackdropFrontA", withFront.Where(k => k < 16).Sum(k => 1 << k));
            mat.SetFloat("_BackdropFrontB", withFront.Where(k => k >= 16).Sum(k => 1 << (k - 16)));
            mat.SetOverrideTag(BackdropTag, names.Count == 0 ? "" : stamp + ";" + string.Join(",", bad) +
                (front.Any(f => f != null) ? ";" + string.Join(",", badFront) : ""));
            EditorUtility.SetDirty(mat);

            note = names.Count == 0
                ? $"Backdrop: no pictures yet. Put some in \"{BackdropFolder}\" and run Install again"
                : $"Backdrop: {names.Count} picture{(names.Count == 1 ? "" : "s")} from \"{BackdropFolder}\"" +
                  (withFront.Count > 0 ? $", {withFront.Count} with a foreground" : "") + $" (about {(names.Count + withFront.Count) * 2} MB)";
            if (extra > 0) note += $". Only the first {MaxBackdrops} by name fit; {extra} left out";
            if (bad.Count > 0) note += ". Couldn't read: " + string.Join(", ", bad.OrderBy(i => i).Select(i => Path.GetFileName(files[i])));
            if (badFront.Count > 0) note += ". Couldn't read the foreground: " + string.Join(", ", badFront.OrderBy(i => i).Select(i => Path.GetFileName(front[i])));
            if (alone.Count > 0)
            {
                string left = string.Join(", ", alone.Select(Path.GetFileName));
                note += $". Not used, no backdrop with that name: {left}";
                Debug.LogWarning($"[LensFX] Not used: {left}. A foreground goes with the backdrop of the same name: " +
                    $"\"beach{FrontSuffix}.png\" with \"beach.png\", both in \"{BackdropFolder}\".");
            }
            return names;
        }

        // One picture as 1920 x 1080 BC7 data, or null if it can't be read. PNG and JPG come from the
        // file itself (Unity's import may have shrunk or compressed them), others as Unity imported them.
        // A foreground keeps its opacity, and its colors become color x opacity.
        static byte[] BackdropSlice(string file, bool isFront)
        {
            string ext = Path.GetExtension(file).ToLowerInvariant();
            Texture2D own = null, small = null;
            Texture src = null;
            RenderTexture rt = null;
            var active = RenderTexture.active;
            try
            {
                if (ext == ".png" || ext == ".jpg" || ext == ".jpeg")
                {
                    own = new Texture2D(2, 2, TextureFormat.RGBA32, true, false);
                    if (own.LoadImage(File.ReadAllBytes(file))) src = own;
                }
                if (src == null)
                {
                    AssetDatabase.ImportAsset(file);
                    src = AssetDatabase.LoadAssetAtPath<Texture2D>(file);
                }
                if (src == null) return null;
                if (isFront)
                {
                    // Before it's resized, so the color of see-through parts can't get into the edges
                    if (own == null || src != own)
                    {
                        if (own != null) UnityEngine.Object.DestroyImmediate(own);
                        rt = RenderTexture.GetTemporary(src.width, src.height, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
                        Graphics.Blit(src, rt);
                        RenderTexture.active = rt;
                        own = new Texture2D(src.width, src.height, TextureFormat.RGBA32, true, false);
                        own.ReadPixels(new Rect(0, 0, src.width, src.height), 0, 0);
                        RenderTexture.active = active;
                        RenderTexture.ReleaseTemporary(rt);
                        rt = null;
                    }
                    if (!TimesOpacity(own))
                        Debug.LogWarning($"[LensFX] \"{file}\" has no see-through parts, so it hides everything behind it. " +
                            "Save it as a PNG with transparency.");
                    src = own;
                }
                if (src == own) src.filterMode = FilterMode.Trilinear;      // smooth when it gets smaller
                // The middle part with the frame's shape
                float shape = (float)src.width / src.height, want = (float)BackdropWidth / BackdropHeight;
                var scale = new Vector2(Mathf.Min(1f, want / shape), Mathf.Min(1f, shape / want));
                rt = RenderTexture.GetTemporary(BackdropWidth, BackdropHeight, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
                Graphics.Blit(src, rt, scale, (Vector2.one - scale) * 0.5f);
                RenderTexture.active = rt;
                small = new Texture2D(BackdropWidth, BackdropHeight, TextureFormat.RGBA32, false, false);
                small.ReadPixels(new Rect(0, 0, BackdropWidth, BackdropHeight), 0, 0);
                if (!isFront)
                {
                    var px = small.GetPixels32();
                    for (int i = 0; i < px.Length; i++) px[i].a = 255;     // see-through parts: BC7 spends nothing on them
                    small.SetPixels32(px);
                }
                small.Apply(false, false);
                EditorUtility.CompressTexture(small, TextureFormat.BC7, 50);
                return small.GetRawTextureData();
            }
            finally
            {
                RenderTexture.active = active;
                if (rt != null) RenderTexture.ReleaseTemporary(rt);
                if (own != null) UnityEngine.Object.DestroyImmediate(own);
                if (small != null) UnityEngine.Object.DestroyImmediate(small);
            }
        }

        // Color x opacity, worked out as light and stored as sRGB again. False if nothing is see-through.
        static bool TimesOpacity(Texture2D t)
        {
            var light = new float[256];
            for (int i = 0; i < 256; i++) light[i] = Mathf.GammaToLinearSpace(i / 255f);
            var code = new byte[4096];                                     // light -> sRGB, by its square root
            for (int i = 0; i < 4096; i++) code[i] = (byte)Mathf.RoundToInt(255f * Mathf.LinearToGammaSpace(i / 4095f * (i / 4095f)));
            var px = t.GetPixels32();
            bool any = false;
            for (int i = 0; i < px.Length; i++)
            {
                byte a = px[i].a;
                if (a == 255) continue;
                any = true;
                float k = a / 255f;
                px[i].r = code[(int)(4095f * Mathf.Sqrt(light[px[i].r] * k) + 0.5f)];
                px[i].g = code[(int)(4095f * Mathf.Sqrt(light[px[i].g] * k) + 0.5f)];
                px[i].b = code[(int)(4095f * Mathf.Sqrt(light[px[i].b] * k) + 0.5f)];
            }
            if (any)
            {
                t.SetPixels32(px);
            }
            t.Apply(true, false);
            return any;
        }

        // One toggle per picture; more than fit go on further pages ("More"). Null without pictures.
        static VRCExpressionsMenu BuildBackdropPictureMenu(string folder, List<string> names)
        {
            int max = VRCExpressionsMenu.MAX_CONTROLS;
            var pages = new List<List<VRCExpressionsMenu.Control>>();
            for (int at = 0; at < names.Count;)
            {
                int n = names.Count - at <= max ? names.Count - at : max - 1;
                pages.Add(Enumerable.Range(at, n).Select(i =>
                    Toggle(names[i], BackdropImageParam, i / (MaxBackdrops - 1f))).ToList());
                at += n;
            }
            string PagePath(int k) => $"{folder}/LensFX_BackdropPictures{k + 1}Menu.asset";
            VRCExpressionsMenu next = null;
            for (int k = pages.Count - 1; k >= 0; k--)
            {
                if (next != null) pages[k].Add(SubMenu("More", next));
                next = BuildMenu(PagePath(k), pages[k]);
            }
            for (int k = pages.Count; AssetDatabase.LoadAssetAtPath<VRCExpressionsMenu>(PagePath(k)) != null; k++)
                AssetDatabase.DeleteAsset(PagePath(k));               // pages from when there were more
            return next;
        }

        // Older packages smoothed auto exposure with a Custom Render Texture; it never worked in
        // VRChat and the shader no longer uses it, so its files go.
        static void DeleteOldAEMemory()
        {
            string byGuid = AssetDatabase.GUIDToAssetPath(OldAEMemoryShaderGuid);
            var paths = new List<string>(OldAEMemoryPaths);
            if (!string.IsNullOrEmpty(byGuid) && !paths.Contains(byGuid)) paths.Add(byGuid);
            foreach (var p in paths)
            {
                if (AssetDatabase.LoadMainAssetAtPath(p) == null) continue;
                if (AssetDatabase.DeleteAsset(p)) Debug.Log("LensFX: removed the old auto exposure memory file " + p);
            }
        }

        static AnimatorController GetFX(VRCAvatarDescriptor avatar)
        {
            var layers = avatar.baseAnimationLayers;
            if (layers == null) return null;
            int i = Array.FindIndex(layers, l => l.type == VRCAvatarDescriptor.AnimLayerType.FX);
            if (i < 0 || layers[i].isDefault) return null;
            return layers[i].animatorController as AnimatorController;
        }

        static AnimatorController GetOrCreateFX(VRCAvatarDescriptor avatar, string folder)
        {
            var layers = avatar.baseAnimationLayers;
            int i = layers == null ? -1 : Array.FindIndex(layers, l => l.type == VRCAvatarDescriptor.AnimLayerType.FX);
            if (i < 0)
            {
                Fail("Select the avatar, find Playable Layers on its VRC Avatar Descriptor, click Customize, then run Install again.");
                return null;
            }

            if (!layers[i].isDefault && layers[i].animatorController != null)
            {
                var existing = layers[i].animatorController as AnimatorController;
                if (existing == null)
                    Fail("The avatar's FX layer isn't a normal Animator Controller asset (an override controller?). Nothing was changed.");
                return existing;
            }

            var fx = AnimatorController.CreateAnimatorControllerAtPath($"{folder}/LensFX_FX.controller");
            Undo.RecordObject(avatar, "Install LensFX");
            avatar.customizeAnimationLayers = true;
            layers[i].isDefault = false;
            layers[i].isEnabled = true;
            layers[i].animatorController = fx;
            avatar.baseAnimationLayers = layers;
            EditorUtility.SetDirty(avatar);
            return fx;
        }

        static VRCExpressionParameters GetOrCreateParameters(VRCAvatarDescriptor avatar, string folder)
        {
            if (avatar.customExpressions && avatar.expressionParameters != null) return avatar.expressionParameters;

            Undo.RecordObject(avatar, "Install LensFX");
            avatar.customExpressions = true;
            if (avatar.expressionParameters == null)
            {
                var p = ScriptableObject.CreateInstance<VRCExpressionParameters>();
                p.parameters = Array.Empty<VRCExpressionParameters.Parameter>();
                AssetDatabase.CreateAsset(p, $"{folder}/LensFX_Parameters.asset");
                avatar.expressionParameters = p;
            }
            EditorUtility.SetDirty(avatar);
            return avatar.expressionParameters;
        }

        static VRCExpressionsMenu GetOrCreateMenu(VRCAvatarDescriptor avatar, string folder)
        {
            if (avatar.customExpressions && avatar.expressionsMenu != null) return avatar.expressionsMenu;

            Undo.RecordObject(avatar, "Install LensFX");
            avatar.customExpressions = true;
            if (avatar.expressionsMenu == null)
                avatar.expressionsMenu = LoadOrCreateMenuAsset($"{folder}/LensFX_RootMenu.asset");
            EditorUtility.SetDirty(avatar);
            return avatar.expressionsMenu;
        }

        static VRCExpressionsMenu LoadOrCreateMenuAsset(string assetPath)
        {
            var menu = AssetDatabase.LoadAssetAtPath<VRCExpressionsMenu>(assetPath);
            if (menu == null)
            {
                menu = ScriptableObject.CreateInstance<VRCExpressionsMenu>();
                AssetDatabase.CreateAsset(menu, assetPath);
            }
            return menu;
        }

        // Aspect ratio -> the 0..1 value the shader expects
        static float ValueFor(float aspect)
        {
            if (aspect <= 0f || Mathf.Abs(aspect - ZeroAspect) < 0.001f) return 0f; // default -> 0
            float t = 1f - Mathf.Log(Mathf.Clamp(aspect, 1f, MaxAspect)) / Mathf.Log(MaxAspect);
            return OffZone + t * (1f - OffZone);
        }

        static bool UsesLensFXParam(VRCExpressionsMenu.Control c) =>
            c != null &&
            ((c.parameter != null && c.parameter.name != null && c.parameter.name.StartsWith(ParamPrefix)) ||
             (c.subParameters != null &&
              c.subParameters.Any(sp => sp != null && sp.name != null && sp.name.StartsWith(ParamPrefix))));

        // A control that uses a LensFX parameter, or a submenu (up to `depth` levels) containing one.
        // Catches the current LensFX menu and the root-level entries made by older versions.
        // A root-menu entry made by LensFX: points at a menu file in LensFX's Generated folder,
        // or (older versions / moved files) leads to a LensFX parameter within a few levels
        static bool IsLensFXEntry(VRCExpressionsMenu.Control c)
        {
            if (c == null) return false;
            if (c.type == VRCExpressionsMenu.Control.ControlType.SubMenu && c.subMenu != null)
            {
                string p = AssetDatabase.GetAssetPath(c.subMenu);
                if (!string.IsNullOrEmpty(p) && p.StartsWith(GeneratedFolder + "/")) return true;
            }
            return ReferencesLensFX(c, 4);
        }

        static bool ReferencesLensFX(VRCExpressionsMenu.Control c, int depth)
        {
            if (c == null) return false;
            if (UsesLensFXParam(c)) return true;
            return depth > 0 &&
                   c.type == VRCExpressionsMenu.Control.ControlType.SubMenu &&
                   c.subMenu != null &&
                   c.subMenu.controls.Any(sub => ReferencesLensFX(sub, depth - 1));
        }

        static AnimationClip MakeClip(string folder, string fileName, EditorCurveBinding binding, AnimationCurve curve) =>
            MakeClip(folder, fileName, new[] { (binding, curve) });

        // A brand-new clip gets all its curves BEFORE the file is created (same reason as menus);
        // an existing clip is cleared and refilled
        static AnimationClip MakeClip(string folder, string fileName,
                                      IList<(EditorCurveBinding binding, AnimationCurve curve)> curves)
        {
            string clipPath = $"{folder}/{fileName}";
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(clipPath);
            bool isNew = clip == null;
            if (isNew) clip = new AnimationClip();
            else clip.ClearCurves();
            foreach (var c in curves) AnimationUtility.SetEditorCurve(clip, c.binding, c.curve);
            if (isNew) AssetDatabase.CreateAsset(clip, clipPath);
            EditorUtility.SetDirty(clip);
            return clip;
        }

        // Older versions used one motion-time clip per slider directly in the avatar's folder
        static void DeleteOldMotionTimeClips(string folder)
        {
            foreach (var name in new[] { "LensFX_On", "LensFX_Off" }
                         .Concat(DrivenProps.Select(d => "LensFX_" + d.prop.TrimStart('_'))))
            {
                string p = $"{folder}/{name}.anim";
                if (AssetDatabase.LoadAssetAtPath<AnimationClip>(p) != null) AssetDatabase.DeleteAsset(p);
            }
        }

        static void EnsureFloatParam(AnimatorController fx, string name, float defaultValue)
        {
            int idx = Array.FindIndex(fx.parameters, p => p.name == name);
            if (idx >= 0 && fx.parameters[idx].type != AnimatorControllerParameterType.Float)
            {
                fx.RemoveParameter(idx);
                idx = -1;
            }
            if (idx < 0) fx.AddParameter(name, AnimatorControllerParameterType.Float);

            var ps = fx.parameters;
            idx = Array.FindIndex(ps, p => p.name == name);
            ps[idx].defaultFloat = defaultValue;
            fx.parameters = ps;
        }

        static void EnsureParam(AnimatorController fx, string name, AnimatorControllerParameterType type)
        {
            int idx = Array.FindIndex(fx.parameters, p => p.name == name);
            if (idx >= 0 && fx.parameters[idx].type == type) return;
            if (idx >= 0) fx.RemoveParameter(idx);
            fx.AddParameter(name, type);
        }

        static AnimatorStateMachine AddFreshLayer(AnimatorController fx, string name)
        {
            var sm = new AnimatorStateMachine { name = name, hideFlags = HideFlags.HideInHierarchy };
            AssetDatabase.AddObjectToAsset(sm, fx);
            fx.AddLayer(new AnimatorControllerLayer
            {
                name = name,
                defaultWeight = 1f,
                stateMachine = sm,
            });
            return sm;
        }

        // Removes every "LensFX ..." layer and any LensFX blend trees left inside the controller
        static void RemoveLensFXLayers(AnimatorController fx)
        {
            int idx;
            while ((idx = Array.FindIndex(fx.layers, l => l.name.StartsWith(LayerPrefix))) >= 0)
                fx.RemoveLayer(idx);

            string assetPath = AssetDatabase.GetAssetPath(fx);
            foreach (var bt in AssetDatabase.LoadAllAssetsAtPath(assetPath).OfType<BlendTree>()
                         .Where(b => b != null && (b.name.StartsWith(LayerPrefix) || b.name.StartsWith(ParamPrefix)))
                         .ToList())
            {
                Undo.DestroyObjectImmediate(bt);
            }
        }

        static string SafeName(string s)
        {
            foreach (char c in Path.GetInvalidFileNameChars()) s = s.Replace(c, '_');
            return string.IsNullOrWhiteSpace(s) ? "Avatar" : s.Trim();
        }

        static void EnsureFolder(string folder)
        {
            if (AssetDatabase.IsValidFolder(folder)) return;
            string parent = Path.GetDirectoryName(folder).Replace('\\', '/');
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(folder));
        }

        static void Fail(string msg) => EditorUtility.DisplayDialog("LensFX", msg, "OK");
    }

    // ---------------------------------------------------------------------- Hide My Avatar
    //
    // It's one more switch in the blend tree of "LensFX Controls", like the depth light's: LensFX/HideMe
    // goes from a clip with all meshes on to one with all meshes off. Install makes both clips with a
    // value nothing reads (_HideMe); every upload fills in the meshes of the finished avatar, after
    // outfit tools (VRCFury, Modular Avatar, optimizers) have added theirs.
    //
    // Keep it free of layers, states and transitions of its own. Builds 147, 149 and 150 had a layer
    // with Write Defaults off, and using it disturbed other animations until the avatar was reset
    // (squished ears, Show Focus and False Color not working).
    //
    // The clips set their values all the time, so they may only use a checkbox nothing else animates.
    // That's the mesh's own one, or else its object's, or that of an object around it.
    public class LensFXHideAtUpload : IVRCSDKPreprocessAvatarCallback
    {
        public const string Marker = "material._HideMe";  // 1 in the clip that hides, 0 in the other

        public int callbackOrder => 1000;                // after every tool that changes meshes or layers

        public bool OnPreprocessAvatar(GameObject avatar)
        {
            try
            {
                Fill(avatar);
            }
            catch (Exception e)
            {
                Debug.LogError("[LensFX] Hide My Avatar couldn't be prepared, so it won't hide everything on this upload. " +
                               "Everything else works. Please send this message over.\n" + e);
            }
            return true;                                 // never stops an upload
        }

        static void Fill(GameObject avatar)
        {
            var descriptor = avatar.GetComponent<VRCAvatarDescriptor>();
            if (descriptor == null || descriptor.baseAnimationLayers == null) return;
            var own = new Dictionary<AnimationClip, bool>();      // the two clips (or a tool's copies): does it hide?
            var taken = new Dictionary<(string path, bool renderer), HashSet<string>>();      // checkbox -> the clips that use it
            foreach (var l in descriptor.baseAnimationLayers.Concat(descriptor.specialAnimationLayers ?? new VRCAvatarDescriptor.CustomAnimLayer[0]))
                Look(l.animatorController, "", own, taken);
            if (own.Count == 0) return;                  // no LensFX, or an older one
            foreach (var a in avatar.GetComponentsInChildren<Animator>(true))        // props with their own
                if (a.gameObject != avatar)
                    Look(a.runtimeAnimatorController, AnimationUtility.CalculateTransformPath(a.transform, avatar.transform), own, taken);
            if (!own.ContainsValue(true) || !own.ContainsValue(false))
                throw new InvalidOperationException("one of its two clips is gone");

            var hide = new Dictionary<EditorCurveBinding, float>();
            int covered = 0;
            var left = new List<string>();
            var twins = new List<string>();
            foreach (var r in avatar.GetComponentsInChildren<Renderer>(true))
            {
                if (IsLensFX(r, avatar.transform)) continue;
                string path = AnimationUtility.CalculateTransformPath(r.transform, avatar.transform);
                if (path == "" || avatar.transform.Find(path) != r.transform)
                {
                    twins.Add(path);                     // an animation only finds the first of two with the same path
                    continue;
                }
                if (!taken.ContainsKey((path, true)))
                {
                    hide[EditorCurveBinding.FloatCurve(path, r.GetType(), "m_Enabled")] = r.enabled ? 1f : 0f;
                    covered++;
                    continue;
                }
                var around = r.transform;                // its object, or the nearest one around it that's free
                string at = path;
                while (around != avatar.transform && MayPause(around.gameObject) &&
                       (taken.ContainsKey((at, false)) || avatar.transform.Find(at) != around))
                {
                    around = around.parent;
                    at = AnimationUtility.CalculateTransformPath(around, avatar.transform);
                }
                if (around != avatar.transform && MayPause(around.gameObject))
                {
                    hide[EditorCurveBinding.FloatCurve(at, typeof(GameObject), "m_IsActive")] = around.gameObject.activeSelf ? 1f : 0f;
                    covered++;
                    continue;
                }
                left.Add(path + "\n" + Why(r.transform, avatar.transform, taken));
            }

            foreach (var o in own)
            {
                foreach (var b in AnimationUtility.GetCurveBindings(o.Key))          // from the last upload
                    if (b.propertyName != Marker) AnimationUtility.SetEditorCurve(o.Key, b, null);
                foreach (var h in hide)
                    AnimationUtility.SetEditorCurve(o.Key, h.Key, AnimationCurve.Constant(0f, 1f / 60f, o.Value ? 0f : h.Value));
                EditorUtility.SetDirty(o.Key);
            }
            AssetDatabase.SaveAssets();

            string note = $"[LensFX] Hide My Avatar covers {covered} of {covered + left.Count + twins.Count} meshes.";
            if (left.Count > 0)
                note += "\nThese stay visible, because hiding them could break what already switches them:\n   " + string.Join("\n   ", left);
            if (twins.Count > 0)
                note += "\nThese stay visible, because another object has the same name in the same place. " +
                        "Rename one of the two in the Hierarchy to have them hidden too:\n   " + string.Join("\n   ", twins);
            if (left.Count + twins.Count == 0) Debug.Log(note);
            else Debug.LogWarning(note);
        }

        // Finds the two clips, and every renderer and object checkbox the other clips animate
        static void Look(RuntimeAnimatorController controller, string under, Dictionary<AnimationClip, bool> own,
                         Dictionary<(string path, bool renderer), HashSet<string>> taken)
        {
            if (controller == null) return;
            foreach (var clip in controller.animationClips)
            {
                if (clip == null) continue;
                var bindings = AnimationUtility.GetCurveBindings(clip);
                int marker = Array.FindIndex(bindings, b => b.propertyName == Marker);
                if (marker >= 0)
                {
                    own[clip] = AnimationUtility.GetEditorCurve(clip, bindings[marker]).Evaluate(0f) > 0.5f;
                    continue;
                }
                foreach (var b in bindings)
                {
                    bool renderer = b.propertyName == "m_Enabled" && typeof(Renderer).IsAssignableFrom(b.type);
                    if (!renderer && !(b.propertyName == "m_IsActive" && b.type == typeof(GameObject))) continue;
                    var key = (under == "" ? b.path : b.path == "" ? under : under + "/" + b.path, renderer);
                    if (!taken.TryGetValue(key, out var clips)) taken[key] = clips = new HashSet<string>();
                    clips.Add(clip.name);
                }
            }
        }

        static bool IsLensFX(Renderer r, Transform avatar)
        {
            for (var t = r.transform; t != null && t != avatar; t = t.parent)
                if (t.name.StartsWith("LensFX", StringComparison.Ordinal)) return true;
            return r.sharedMaterials.Any(m => m != null && m.shader != null && m.shader.name.StartsWith("LensFX/", StringComparison.Ordinal));
        }

        // Can the whole object go off for a while? Not with LensFX in it, or with anything that does more
        // than move or draw what's hidden anyway (contacts, sounds, scripts)
        static bool MayPause(GameObject go) =>
            go.GetComponentsInChildren<Component>(true).All(Harmless) &&
            !go.GetComponentsInChildren<Transform>(true).Any(t => t.name.StartsWith("LensFX", StringComparison.Ordinal));

        static bool Harmless(Component c) =>
            c == null || c is Transform || c is Renderer || c is MeshFilter || c is ParticleSystem || c is Cloth ||
            c is VRCConstraintBase || (c is Animator a && a.runtimeAnimatorController == null) ||
            c.GetType().Name == "VRCPhysBone" || c.GetType().Name == "VRCPhysBoneCollider" || OnlyInUnity(c);

        // Setup components of tools (VRCFury, Modular Avatar, optimizers...): VRChat only runs its own
        // scripts and Final IK on an avatar, all others are gone after the upload
        static bool OnlyInUnity(Component c)
        {
            string from = c.GetType().Namespace ?? "";
            return c is MonoBehaviour && from != "" && !from.StartsWith("VRC", StringComparison.Ordinal) &&
                   !from.StartsWith("RootMotion", StringComparison.Ordinal);
        }

        // For the Console: what's in the way, from the mesh outwards
        static string Why(Transform mesh, Transform avatar, Dictionary<(string path, bool renderer), HashSet<string>> taken)
        {
            var lines = new List<string>();
            void Say(string what, (string, bool) key)
            {
                if (taken.TryGetValue(key, out var clips))
                    lines.Add($"      {what} is animated by: {string.Join(", ", clips.Take(6))}{(clips.Count > 6 ? ", ..." : "")}");
            }
            Say("Its own checkbox", (AnimationUtility.CalculateTransformPath(mesh, avatar), true));
            for (var t = mesh; t != avatar; t = t.parent)
            {
                Say($"Object \"{t.name}\"", (AnimationUtility.CalculateTransformPath(t, avatar), false));
                if (MayPause(t.gameObject)) continue;
                var others = t.GetComponentsInChildren<Component>(true).Where(c => !Harmless(c)).Select(c => c.GetType().Name).Distinct().Take(6);
                lines.Add($"      Object \"{t.name}\" also holds: {string.Join(", ", others.DefaultIfEmpty("LensFX"))}");
                break;
            }
            return string.Join("\n", lines);
        }
    }
}
