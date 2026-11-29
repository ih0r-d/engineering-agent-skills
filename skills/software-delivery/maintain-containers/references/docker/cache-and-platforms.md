# Container build cache and platform behavior

Load when builds are slow, cache changes affect correctness, or an image behaves differently across
architectures.

- Order stable dependency descriptors before frequently changing source only when doing so preserves
  build semantics. Cache mounts can accelerate package downloads but are not part of the resulting
  image; builds must remain correct with an empty cache.
- BuildKit cache mounts and secret mounts have builder-specific behavior. Inspect the configured
  frontend and builder; do not assume every legacy builder supports the same options.
- Multi-platform manifests may select different base-image variants. Verify architecture-specific
  packages, native extensions, and executable formats on each promised target. A successful amd64
  build does not establish arm64 runtime correctness.
- Compare cold and warm builds on the same platform and inputs. Confirm cache reuse preserves output
  behavior. Treat speed or image size changes as platform-specific measurements.

Validate config without exposing interpolated secrets. Build or start services only when authorized,
using an isolated project, ports, volumes, and cache scope.

Sources: [Docker build best practices](https://docs.docker.com/build/building/best-practices/),
[Multi-platform builds](https://docs.docker.com/build/building/multi-platform/).
