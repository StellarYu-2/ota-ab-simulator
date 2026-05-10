# 云部署说明

这个项目可以直接部署到 Render 或 Railway。部署后别人只需要打开公网 URL，例如：

```text
https://你的服务名.onrender.com/console
https://你的服务名.up.railway.app/console
```

## 已包含的部署文件

- `requirements.txt`：云平台安装依赖入口，复用 `pyproject.toml`。
- `.python-version`：固定 Python 3.11.9，避免平台默认版本变化造成兼容性问题。
- `scripts/start_web.py`：云端启动脚本，启动前初始化 dummy 固件仓库和模拟设备状态。
- `render.yaml`：Render Blueprint 配置。
- `railway.json`：Railway Config as Code 配置。
- `Procfile`：备用 Web 进程启动声明。

## Render 部署

1. 把项目推送到 GitHub。
2. 打开 Render Dashboard，选择 `New` -> `Blueprint`。
3. 连接这个 GitHub 仓库，Render 会读取根目录的 `render.yaml`。
4. 如果你选择的是 `New` -> `Web Service`，则手动填写：
   - Runtime: `Python`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python scripts/start_web.py`
   - Health Check Path: `/health`
5. 部署完成后打开：

```text
https://你的服务名.onrender.com/console
https://你的服务名.onrender.com/dashboard
```

## Railway 部署

1. 把项目推送到 GitHub。
2. 打开 Railway，选择 `New Project` -> `Deploy from GitHub repo`。
3. 选择这个仓库。
4. Railway 会读取 `railway.json`，使用：
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python scripts/start_web.py`
   - Healthcheck Path: `/health`
5. 在 `Settings` 或 `Networking` 里生成公开域名。
6. 打开：

```text
https://你的服务名.up.railway.app/console
https://你的服务名.up.railway.app/dashboard
```

## 演示注意事项

云端版本是公开演示环境，不是生产设备管理平台。所有访问者共享同一个模拟设备状态，所以多人同时点击会互相影响。

免费实例的磁盘通常不是长期持久化的。本项目的启动脚本会在服务启动时重新初始化 dummy 固件和设备状态，这对演示更稳定。
