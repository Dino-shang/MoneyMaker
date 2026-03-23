<div align="center">
<h1 align="center">MoneyMaker 💸</h1>

<br>
只需提供一个视频 <b>主题</b> 或 <b>关键词</b> ，就可以全自动生成视频文案、视频素材、视频字幕、视频背景音乐，然后合成一个高清的短视频。
</br>

<h4>Web界面</h4>

![](docs/webui.jpg)

<h4>API界面</h4>

![](docs/api.jpg)

</div>

## 功能特性 🎯

- [x] 完整的 **MVC架构**，代码 **结构清晰**，易于维护，支持 `API` 和 `Web界面`
- [x] 支持视频文案 **AI自动生成**，也可以**自定义文案**
- [x] 支持多种 **高清视频** 尺寸
    - [x] 竖屏 9:16，`1080x1920`
    - [x] 横屏 16:9，`1920x1080`
- [x] 支持 **批量视频生成**，可以一次生成多个视频，然后选择一个最满意的
- [x] 支持 **视频片段时长** 设置，方便调节素材切换频率
- [x] 支持 **中文** 和 **英文** 视频文案
- [x] 支持 **多种语音** 合成，可 **实时试听** 效果
- [x] 支持 **字幕生成**（edge / whisper / **whisperx** 强制对齐），可调整 `字体`、`位置`、`颜色`、`大小`、`描边`
- [x] **视频拼接**优先使用 **FFmpeg** 合并片段，减少多级重编码耗时（见 `[video]` 配置）
- [x] 支持 **背景音乐**，随机或者指定音乐文件，可设置`背景音乐音量`
- [x] 视频素材来源 **高清**，而且 **无版权**，也可以使用自己的 **本地素材**
- [x] 支持 **OpenAI**、**Moonshot**、**Azure**、**gpt4free**、**one-api**、**通义千问**、**Google Gemini**、**Ollama**、**DeepSeek**、 **文心一言**, **Pollinations**、**ModelScope** 等多种模型接入
    - 中国用户建议使用 **DeepSeek**


### 后期计划 📅

- [ ] GPT-SoVITS 配音支持
- [ ] 优化语音合成，利用大模型，使其合成的声音，更加自然，情绪更加丰富
- [ ] 增加视频转场效果，使其看起来更加的流畅
- [ ] 增加更多视频素材来源，优化视频素材和文案的匹配度
- [ ] 增加视频长度选项：短、中、长
- [ ] 支持更多的语音合成服务商，比如 OpenAI TTS
- [ ] 自动上传到YouTube平台

## 配置要求 📦

- 建议最低 CPU **4核** 或以上，内存 **4G** 或以上，显卡非必须
- Windows 10 或 MacOS 11.0 以上系统


## 快速开始 🚀

### Windows一键启动包

下载一键启动包，解压直接使用（路径不要有 **中文**、**特殊字符**、**空格**）

- 百度网盘（v1.2.6）: https://pan.baidu.com/s/1wg0UaIyXpO3SqIpaq790SQ?pwd=sbqx 提取码: sbqx
- Google Drive (v1.2.6): https://drive.google.com/file/d/1HsbzfT7XunkrCrHw5ncUjFX8XX4zAuUh/view?usp=sharing

下载后，建议先**双击执行** `update.bat` 更新到**最新代码**，然后双击 `start.bat` 启动

启动后，会自动打开浏览器（如果打开是空白，建议换成 **Chrome** 或者 **Edge** 打开）

## 安装部署 📥

### 前提条件

- 尽量不要使用 **中文路径**，避免出现一些无法预料的问题
- 请确保你的 **网络** 是正常的，VPN需要打开`全局流量`模式

#### ① 克隆代码

```shell
git clone https://github.com/Dino-shang/MoneyMaker.git
cd MoneyMaker
```

#### ② 修改配置文件（可选，建议启动后也可以在 WebUI 里面配置）

- 将 `config.example.toml` 文件复制一份，命名为 `config.toml`
- 按照 `config.toml` 文件中的说明，配置好 `pexels_api_keys` 和 `llm_provider`，并根据 llm_provider 对应的服务商，配置相关的 API Key
- **可选**：复制 `.env.example` 为 `.env`，在环境变量中填写密钥（会覆盖 TOML 中的同名配置）；或通过环境变量 `MONEYMAKER_CONFIG` / `CONFIG_PATH` 指定自定义配置文件路径
- **WhisperX 字幕**（`subtitle_provider = "whisperx"`）：默认使用 CPU，需额外安装 `pip install -r requirements-whisperx.txt`；有 NVIDIA GPU 时可在 `[whisperx]` 中设置 `device = "cuda"`、`compute_type = "float16"` 等，并先安装与驱动匹配的 **CUDA 版 PyTorch**（见 https://pytorch.org ）


#### 视频性能（FFmpeg 合并）

素材片段合成阶段优先调用 **FFmpeg**（先尝试无损拼接，失败则单次重编码合并），避免旧版 MoviePy 逐段合并带来的 **O(n²) 级编码**。可在 `config.toml` 的 **`[video]`** 中调整 `ffmpeg_preset`、`ffmpeg_crf`。若合并仍失败，会自动回退到 MoviePy 方式。

### Docker部署 🐳

#### ① 启动Docker

如果未安装 Docker，请先安装 https://www.docker.com/products/docker-desktop/

如果是Windows系统，请参考微软的文档：

1. https://learn.microsoft.com/zh-cn/windows/wsl/install
2. https://learn.microsoft.com/zh-cn/windows/wsl/tutorials/wsl-containers

```shell
cd MoneyMaker
docker-compose up
```

> 注意：最新版的docker安装时会自动以插件的形式安装docker compose，启动命令调整为docker compose up

#### ② 访问Web界面

打开浏览器，访问 http://0.0.0.0:8501

#### ③ 访问API文档

打开浏览器，访问 http://0.0.0.0:8080/docs 或者 http://0.0.0.0:8080/redoc

#### ① 创建虚拟环境

建议使用 [conda](https://conda.io/projects/conda/en/latest/user-guide/install/index.html) 创建 python 虚拟环境

```shell
git clone https://github.com/Dino-shang/MoneyMaker.git MoneyMaker
cd MoneyMaker
conda create -n MoneyMaker python=3.11
conda activate MoneyMaker
pip install -r requirements.txt
```

#### ② 安装好 ImageMagick

- Windows:
    - 下载 https://imagemagick.org/script/download.php 选择Windows版本，切记一定要选择 **静态库** 版本，比如
      ImageMagick-7.1.1-32-Q16-x64-**static**.exe
    - 安装下载好的 ImageMagick，**注意不要修改安装路径**
    - 修改 `配置文件 config.toml` 中的 `imagemagick_path` 为你的 **实际安装路径**

- MacOS:
  ```shell
  brew install imagemagick
  ````
- Ubuntu
  ```shell
  sudo apt-get install imagemagick
  ```
- CentOS
  ```shell
  sudo yum install ImageMagick
  ```

#### ③ 启动Web界面 🌐

请到本项目 **`根目录`** 下执行以下命令

###### Windows

```bat
webui.bat
```

###### MacOS or Linux

```shell
sh webui.sh
```

启动后，会自动打开浏览器（如果打开是空白，建议换成 **Chrome** 或者 **Edge** 打开）

#### ④ 启动API服务 🚀

```shell
python main.py
```

启动后，可以查看 `API文档` http://127.0.0.1:8080/docs 或者 http://127.0.0.1:8080/redoc 直接在线调试接口，快速体验。

## 语音合成 🗣

所有支持的声音列表，可以查看：[声音列表](./docs/voice-list.txt)

## 字幕生成 📜

当前支持 3 种字幕生成方式：

- **edge**: 生成`速度快`，依赖 TTS 时间轴；质量可能不稳定
- **whisper**: `faster-whisper` 转写 + 脚本校正；速度较慢，质量较稳
- **whisperx**: 转写 + **强制对齐**，字幕时间轴更贴声音；默认 CPU，需 `pip install -r requirements-whisperx.txt`，可选 CUDA 加速（见 `[whisperx]`）

可以修改 `config.toml` 中的 `subtitle_provider` 进行切换。自定义音频且无 TTS 时间轴时，会自动用 **whisperx**（若已安装）或 **whisper** 从音频生成字幕。成片阶段会将**视频时长与配音对齐**，并对 SRT **最后一条结束时间**做贴近音频结尾的微调，减轻「声画不同步」观感。

> 注意：

1. **whisper** 模式常需从 HuggingFace 下载模型（约 3GB 量级），请保证网络可用或使用下文网盘镜像放到 `models/`。  
2. **whisperx** 依赖 PyTorch；默认 CPU 即可运行，首次对齐模型会从网络拉取，请保持网络畅通或自行配置 HuggingFace 镜像。  
3. **`subtitle_provider` 留空**表示不生成字幕。  
4. 若识别语言与音频不符，可在 `[whisperx]` 中设置 `language`（如 `zh`、`en`）。

> 由于国内无法访问 HuggingFace，可以在hfmirror下载 `whisper-large-v3` 的模型文件

## 背景音乐 🎵

用于视频的背景音乐，位于项目的 `resource/songs` 目录下。

## 字幕字体 🅰

用于视频字幕的渲染，位于项目的 `resource/fonts` 目录下，你也可以放进去自己的字体。
