# 开发与发布

## 仓库目录

| 目录 | 内容 |
|---|---|
| `upstream/` | pstack 和 cursor-team-kit 的固定快照，以及来源和文件指纹。 |
| `adapters/codex/` | Codex 插件清单、技能和资源白名单、宿主工具映射及覆盖文件。 |
| `plugins/devflow/` | 由构建生成的 Codex 安装包。 |
| `.agents/plugins/marketplace.json` | GitHub 和本地市场共用的索引，指向 `plugins/devflow/`。 |
| `tools/`、`tests/` | 构建脚本和验证用例。 |
| `dist/` | 本地构建生成的 ZIP 和开发用市场目录。 |

在 `adapters/codex/` 修改宿主差异。[入口清单](../adapters/codex/entries.json)定义打包的技能、Playbook 和附件，[绑定规则](../adapters/codex/bindings.json)约束文本替换及命中次数。构建核对[上游锁定文件](../upstream/lock.json)，然后用同一份文件清单生成目录和 ZIP。[构建脚本](../tools/build.py)

更新上游时，从选定的提交导入原始快照，更新锁定指纹，再审查技能、依赖和工作流的变化。[pstack 源码](https://github.com/cursor/plugins/tree/main/pstack)

## 本地开发

在仓库根目录使用 Python 3.9 或更新版本构建。通过本地市场安装时，可以试用尚未发布的构建。

```sh
python3 tools/build.py
python3 tools/build.py --check
codex plugin marketplace add "$PWD/dist/codex"
codex plugin add devflow@devflow-local
```

`dist/codex/` 是本地市场根目录，`dist/devflow-codex-<版本>.zip` 包含独立的插件目录内容。需要复查仓库将发布的目录时，运行 `python3 tools/build.py --sync-marketplace`。

## 测试

```sh
uv run --no-project --with pyyaml==6.0.3 python -m unittest discover -s tests -v
python3 tests/codex_install.py --all
```

单元测试覆盖来源、打包、技能入口和工作树审计。CLI 集成测试用隔离配置及本地回环端点验证安装、发现、显式调用和资源加载。[测试目录](../tests/)

## 发布

发布新版本时，在源码提交中更新[插件清单](../adapters/codex/plugin.json)的版本。推送源码到 `main` 后，**Publish Codex plugin** 会在 GitHub Actions 上构建并运行测试，通过后把有变化的 `plugins/devflow/` 提交到 `main`。构建完成后可以用 `git pull --ff-only` 同步发布提交。[发布工作流](../.github/workflows/publish-codex.yml)
