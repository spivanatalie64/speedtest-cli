# Maintainer: Natalie
# Contributor: Arch Linux contributors

pkgname=speedtest-cli
pkgver=3.0.0
pkgrel=1
pkgdesc='Command line interface for testing internet bandwidth using speedtest.net'
url='https://gitlab.acreetionos.org/natalie/speedtest-cli'
arch=('any')
license=('Apache-2.0')
depends=('python')
makedepends=(
  'python-build'
  'python-installer'
  'python-hatchling'
  'python-pytest'
)
source=("${pkgname}-${pkgver}.tar.gz::${url}/-/archive/v${pkgver}/${pkgname}-v${pkgver}.tar.gz")
sha512sums=('abf03605dff58582c96aa7c914a966d67d3eb3d112190ac875fbf8b39517c0778815373faeca63f8958e3c3933fb58f089d2ebe9d171584dbee2733f4f3fe11d')

build() {
  cd ${pkgname}-v${pkgver}
  python -m build --wheel --no-isolation
}

check() {
  cd ${pkgname}-v${pkgver}
  PYTHONPATH=src pytest -m 'not network'
}

package() {
  cd ${pkgname}-v${pkgver}
  python -m installer --destdir="${pkgdir}" dist/*.whl
  install -Dm 644 LICENSES/Apache-2.0.txt -t "${pkgdir}/usr/share/licenses/${pkgname}"
  install -Dm 644 README.md -t "${pkgdir}/usr/share/doc/${pkgname}"
  install -Dm 644 speedtest.1 -t "${pkgdir}/usr/share/man/man1"
}

# vim: ts=2 sw=2 et:
