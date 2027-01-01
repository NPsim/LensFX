// LensFX Gray Card: a plain 18% gray card for white balance, lit by the world like an avatar.
//
// It only draws in VRChat's camera, and only while LensFX Controller asks for it (_Calib = 5/8):
// the card's lit color, painted on a small patch in the middle of the picture. LensFX reads it
// there, draws its color chart over it and tells the app the light's color. The light is worked
// out where the card IS (its own place in the world), not where the patch is drawn.
//
// It's in the opaque queue, so real-time shadows and every real-time light work as on an avatar.
Shader "LensFX/GrayCard"
{
    Properties
    {
        [HideInInspector] _Calib ("Chart phase over 8 (set by the app; 5 = gray card)", Float) = 0
    }

    CGINCLUDE
    #include "UnityCG.cginc"
    #include "UnityLightingCommon.cginc"
    #include "AutoLight.cginc"

    float _Calib;
    float _VRChatCameraMode, _VRChatMirrorMode;

    struct cardIn
    {
        float4 vertex : POSITION;
        float2 uv : TEXCOORD0;
        float2 uv1 : TEXCOORD1;
        UNITY_VERTEX_INPUT_INSTANCE_ID
    };
    struct cardOut
    {
        float4 pos : SV_POSITION;
        float2 uv : TEXCOORD0;
        nointerpolation float3 at : TEXCOORD1;          // where the light is measured
        nointerpolation float3 n : TEXCOORD2;           // the card faces the camera
        nointerpolation float3 ambient : TEXCOORD3;
        UNITY_SHADOW_COORDS(4)
        UNITY_VERTEX_OUTPUT_STEREO
    };

    bool Measuring() { return _VRChatCameraMode > 0.5 && _VRChatMirrorMode < 0.5 && abs(_Calib * 8.0 - 5.0) < 0.5; }

    float3 EyePos()                                     // between the eyes in VR, so both see the same card
    {
        #if defined(USING_STEREO_MATRICES)
        return 0.5 * (unity_StereoWorldSpaceCameraPos[0] + unity_StereoWorldSpaceCameraPos[1]);
        #else
        return _WorldSpaceCameraPos;
        #endif
    }

    // The card's middle, facing and size: in front of your head, on the camera's side
    void Card(out float3 at, out float3 n, out float size)
    {
        float3 home = mul(unity_ObjectToWorld, float4(0, 0, 0, 1)).xyz;
        size = length(mul((float3x3)unity_ObjectToWorld, float3(1, 0, 0)));
        float3 to = EyePos() - home;
        float d = length(to);
        n = d > 1e-4 ? to / max(d, 1e-4) : float3(0, 0, 1);
        at = home + n * min(1.4 * size, 0.5 * d);
    }

    // The card's corner in the world (quad = -0.5..0.5), upright as far as possible
    float3 Corner(float3 at, float3 n, float size, float2 quad)
    {
        float3 r = cross(abs(n.y) > 0.99 ? float3(0, 0, 1) : float3(0, 1, 0), n);
        r /= max(length(r), 1e-4);
        return at + (r * quad.x * 1.4 + cross(n, r) * quad.y) * size;
    }

    cardOut vertCard(cardIn v)
    {
        cardOut o;
        UNITY_INITIALIZE_OUTPUT(cardOut, o);
        UNITY_SETUP_INSTANCE_ID(v);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
        float size;
        Card(o.at, o.n, size);
        o.uv = v.uv;

        o.ambient = max(ShadeSH9(float4(o.n, 1.0)), 0.0);
        #if defined(VERTEXLIGHT_ON)
        o.ambient += Shade4PointLights(unity_4LightPosX0, unity_4LightPosY0, unity_4LightPosZ0,
                                       unity_LightColor[0].rgb, unity_LightColor[1].rgb, unity_LightColor[2].rgb,
                                       unity_LightColor[3].rgb, unity_4LightAtten0, o.at, o.n);
        #endif

        // Shadows: looked up at the card's middle, wherever the patch is drawn
        o.pos = UnityWorldToClipPos(o.at);
        v.vertex = mul(unity_WorldToObject, float4(o.at, 1.0));
        UNITY_TRANSFER_SHADOW(o, v.uv1);

        if (Measuring())
        {
            // A patch in the middle of the picture, in front of everything
            #if defined(UNITY_REVERSED_Z)
            o.pos = float4((v.uv - 0.5) * 0.16, 0.99999, 1.0);
            #else
            o.pos = float4((v.uv - 0.5) * 0.16, -0.99999, 1.0);
            #endif
        }
        else o.pos = float4(2.0, 2.0, 2.0, 1.0);        // nothing: outside the picture
        return o;
    }

    // A 2 x 2 check of 18% and 9% gray: how LensFX tells it's really the card
    float CardGray(float2 uv)
    {
        float2 q = step(0.5, uv);
        return abs(q.x - q.y) < 0.5 ? 0.18 : 0.09;
    }

    float3 OneLight(cardOut i)                          // this pass's light on the card
    {
        UNITY_LIGHT_ATTENUATION(atten, i, i.at);
        #if defined(USING_DIRECTIONAL_LIGHT)
        float3 l = _WorldSpaceLightPos0.xyz;
        #else
        float3 l = normalize(_WorldSpaceLightPos0.xyz - i.at);
        #endif
        return _LightColor0.rgb * (saturate(dot(i.n, l)) * atten);
    }
    float4 fragCard(cardOut i) : SV_Target              // the main light, light probes and small lights
    {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
        return float4((OneLight(i) + i.ambient) * CardGray(i.uv), 1.0);
    }
    float4 fragMore(cardOut i) : SV_Target              // every further light, added
    {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
        return float4(OneLight(i) * CardGray(i.uv), 1.0);
    }
    ENDCG

    SubShader
    {
        Tags
        {
            "Queue"="Geometry+400"
            "RenderType"="Opaque"
            "IgnoreProjector"="True"
            "DisableBatching"="True"
            "VRCFallback"="Hidden"
        }
        Cull Off

        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            CGPROGRAM
            #pragma vertex vertCard
            #pragma fragment fragCard
            #pragma target 5.0
            #pragma multi_compile_fwdbase nolightmap nodynlightmap nodirlightmap
            #pragma multi_compile_instancing
            ENDCG
        }

        Pass
        {
            Tags { "LightMode"="ForwardAdd" }
            Blend One One
            ZWrite Off
            CGPROGRAM
            #pragma vertex vertCard
            #pragma fragment fragMore
            #pragma target 5.0
            #pragma multi_compile_fwdadd_fullshadows
            #pragma multi_compile_instancing
            ENDCG
        }

        // The depth texture (real-time sun shadows are worked out from it): the card where it
        // really is. The renderer has Cast Shadows off, so it throws none itself.
        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            CGPROGRAM
            #pragma vertex vertDepth
            #pragma fragment fragDepth
            #pragma target 5.0
            #pragma multi_compile_instancing

            struct depthOut
            {
                float4 pos : SV_POSITION;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            depthOut vertDepth(cardIn v)
            {
                depthOut o;
                UNITY_INITIALIZE_OUTPUT(depthOut, o);
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 at, n;
                float size;
                Card(at, n, size);
                o.pos = Measuring() ? UnityWorldToClipPos(Corner(at, n, size, v.uv - 0.5))
                                               : float4(2.0, 2.0, 2.0, 1.0);
                return o;
            }
            float4 fragDepth(depthOut i) : SV_Target { return 0; }
            ENDCG
        }
    }
    FallBack Off
}
