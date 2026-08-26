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
sha512sums=('b764b81469a9eabff5c14cc83b723527bb434f774c8b7c591f75e264948305e1a1a54c4789e1723bf6fb9377ab35c4add35b7638ab70bcb1ccb125ae8bbe9de6')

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
