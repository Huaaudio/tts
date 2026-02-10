import streamlit as st
import requests
import json
import binascii

# 定义 API 端点
API_URL = "https://api.minimax.io/v1/t2a_v2"

# 预设一些音色 ID (来自 API 文档描述)
VOICE_OPTIONS = {
    "中文男声": "Chinese (Mandarin)_Lyrical_Voice",
    "中文女声": "Chinese (Mandarin)_HK_Flight_Attendant",
    "English Graceful Lady": "English_Graceful_Lady",
    "English Insightful Speaker": "English_Insightful_Speaker",
    "English Radiant Girl": "English_radiant_girl",
    "English Persuasive Man": "English_Persuasive_Man",
    "English Lucky Robot": "English_Lucky_Robot",
    "Japanese Whisper Belle": "Japanese_Whisper_Belle",
}

# 预设模型列表
MODEL_OPTIONS = [
    "speech-2.6-turbo",
    "speech-2.6-hd",
    "speech-2.8-turbo",
    "speech-2.8-hd"
]

# 预设情感列表
EMOTION_OPTIONS = [
    "auto", "happy", "sad", "angry", "fearful", "disgusted", "surprised", "calm", "fluent", "whisper"
]

def generate_audio(api_key, text, voice_id, model_version, emotion):
    """
    调用 MiniMax T2A API 生成音频
    """
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    voice_setting = {
        "voice_id": voice_id,
        "speed": 1,
        "vol": 1,
        "pitch": 0
    }
    if emotion and emotion != "auto":
        voice_setting["emotion"] = emotion

    # 构建请求体，参考 OpenAPI Spec
    payload = {
        "model": model_version,
        "text": text,
        "stream": False,  # Streamlit 播放完整音频更简单，这里使用非流式
        "language_boost": "auto",
        "voice_setting": voice_setting,
        "audio_setting": {
            "sample_rate": 32000,
            "bitrate": 128000,
            "format": "mp3",
            "channel": 1
        },
        "output_format": "hex"  # 显式请求 hex 格式
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"API 请求失败: {e}")
        return None

def main():
    st.set_page_config(page_title="MiniMax TTS Playground", page_icon="🎧")
    
    st.title("🎧 MiniMax Text-to-Speech (T2A)")
    st.markdown("输入文本，选择音色，生成并试听语音。")

    # --- 侧边栏配置 ---
    with st.sidebar:
        st.header("配置")
        
        #api_key = st.text_input("MiniMax API Key", type="password", help="请输入你的 API Key (Bearer Token)")
        api_key= r"sk-api-xDiyj4lBVS5tWstv4XGCwAkhm9P1rZHyEx-R3aY6QcvQh9LA1RHFbYY_Y-rKKFp3uYO7R-mlS3SYWowHbBCTR781jZ1EVpi7W8pydULxZ9lqU4GRzfuNco4"
        if not api_key:
            st.warning("请先输入 API Key 以使用功能。")

        selected_model = st.selectbox("选择模型", MODEL_OPTIONS, index=0)
        
        # 音色选择
        voice_label = st.selectbox("选择预设音色", list(VOICE_OPTIONS.keys()))
        selected_voice_id = VOICE_OPTIONS[voice_label]
        
        # 允许用户手动输入 Voice ID
        custom_voice_id = st.text_input("或输入自定义 Voice ID", placeholder="例如: male-qn-qingse")
        if custom_voice_id:
            selected_voice_id = custom_voice_id
            
        st.info(f"当前使用的 Voice ID: `{selected_voice_id}`")
        
        # 情感选择
        selected_emotion = st.selectbox("选择情感", EMOTION_OPTIONS, index=0)

    # --- 主界面 ---
    text_input = st.text_area(
        "输入文本 (支持中英文)", 
        height=150, 
        value="The real danger is not that computers start thinking like people, but that people start thinking like computers."
    )

    if st.button("生成语音", type="primary"):
        if not api_key:
            st.error("请在侧边栏输入 API Key。")
        elif not text_input.strip():
            st.error("请输入要转换的文本。")
        else:
            with st.spinner("正在合成语音..."):
                result = generate_audio(api_key, text_input, selected_voice_id, selected_model, selected_emotion)

                if result:
                    base_resp = result.get("base_resp", {})
                    status_code = base_resp.get("status_code")
                    
                    if status_code == 0:
                        # 获取 Hex 编码的音频数据
                        audio_hex = result.get("data", {}).get("audio")
                        trace_id = result.get("trace_id")
                        
                        if audio_hex:
                            try:
                                # 关键步骤：将 Hex 字符串解码为二进制
                                audio_bytes = binascii.unhexlify(audio_hex)
                                
                                st.success("生成成功！")
                                st.audio(audio_bytes, format="audio/mp3")
                                
                                with st.expander("查看详细信息"):
                                    st.json(result["extra_info"])
                                    st.text(f"Trace ID: {trace_id}")
                                    
                            except Exception as e:
                                st.error(f"音频解码失败: {e}")
                        else:
                            st.error("API 返回成功，但未包含音频数据。")
                    else:
                        st.error(f"生成失败。错误代码: {status_code}")
                        st.error(f"错误信息: {base_resp.get('status_msg')}")
                        st.json(result) # 打印完整响应以便调试

if __name__ == "__main__":
    main()
