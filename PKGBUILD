# Maintainer: Natalie
# Contributor: Arch Linux contributors

pkgname=speedtest-cli
pkgver=3.1.0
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
sha512sums=('864a87054e711ecba9781bd8fb2a9a0db6d25cff0fcc8f6634fefa77037435610697c69818dbef12e3716e4fd7a578da3a308da8377c2512d78b784ce58eb866')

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
