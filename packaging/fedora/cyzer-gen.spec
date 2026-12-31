%{!?cyzer_version: %global cyzer_version 0.1.0}
%{!?cyzer_release: %global cyzer_release 1.lab.1}
%{!?bundle_version: %global bundle_version 0.1.0-lab.1}
%{!?bundle_arch: %global bundle_arch x86_64}
%{!?rpm_arch: %global rpm_arch x86_64}

Name:           cyzer-gen
Version:        %{cyzer_version}
Release:        %{cyzer_release}%{?dist}
Summary:        Local-only password and passphrase generator (Lab)
License:        LicenseRef-proprietary
URL:            https://github.com/jorgeh-nemesis/CyzerGen-Linux-FOSS
Source0:        cyzer-gen-%{bundle_version}-linux-%{bundle_arch}.tar.gz
BuildArch:      %{rpm_arch}
ExclusiveArch:  %{rpm_arch}

# Runtime libraries are bundled in a private libdir; do not advertise
# private copies of libsodium or libwgpu as system provides.
%global __provides_exclude_from ^%{_libdir}/cyzer-gen/.*
%global __requires_exclude_from ^%{_libdir}/cyzer-gen/.*
# Those two sonames are shipped inside the private libdir and resolved by the
# launcher's LD_LIBRARY_PATH; do not require system packages for them.
%global __requires_exclude ^(libsodium\\.so\\.23|libwgpu_native\\.so).*$
%global debug_package %{nil}
%global _build_id_links none

Requires:       libwayland-client
Requires:       libxkbcommon
Requires:       libxcb
Requires:       harfbuzz
Requires:       fontconfig
Requires:       freetype
Requires:       mesa-libGL
Requires:       vulkan-loader
Requires:       mesa-vulkan-drivers
Requires:       libsecret
Requires:       glib2

%description
Cyzer Gen (Lab) is the native Linux desktop build of Cyzer Gen. It generates
passwords and passphrases locally with live entropy feedback, presets, recent
history, an optional PIN lock and a PT-BR (default) or English interface.
No network capability is declared; secrets and settings stay on the local
machine. The RPM bundles the app binary, its private runtime libraries and the
Inter / JetBrains Mono fonts matching the Android visual design.

%prep
%setup -q -n cyzer-gen-%{bundle_version}-linux-%{bundle_arch}

%build
# Prebuilt by scripts/package-linux.sh with the pinned Blood toolchain.

%install
mkdir -p %{buildroot}%{_bindir} %{buildroot}%{_libexecdir}/cyzer-gen \
         %{buildroot}%{_libdir}/cyzer-gen \
         %{buildroot}%{_datadir}/cyzer-gen/fonts \
         %{buildroot}%{_datadir}/cyzer-gen/brand \
         %{buildroot}%{_datadir}/applications \
         %{buildroot}%{_datadir}/metainfo \
         %{buildroot}%{_datadir}/icons/hicolor/scalable/apps
install -m 0755 bin/cyzer-gen %{buildroot}%{_libexecdir}/cyzer-gen/cyzer-gen
install -m 0755 lib/libwgpu_native.so %{buildroot}%{_libdir}/cyzer-gen/libwgpu_native.so
install -m 0755 lib/libsodium.so.23 %{buildroot}%{_libdir}/cyzer-gen/libsodium.so.23
install -m 0644 share/cyzer-gen/fonts/* %{buildroot}%{_datadir}/cyzer-gen/fonts/
install -m 0644 share/cyzer-gen/brand/cyzer-gen-icon.rgba %{buildroot}%{_datadir}/cyzer-gen/brand/cyzer-gen-icon.rgba
install -m 0644 share/applications/org.cyzer.gen.desktop %{buildroot}%{_datadir}/applications/org.cyzer.gen.desktop
install -m 0644 share/metainfo/org.cyzer.gen.metainfo.xml %{buildroot}%{_datadir}/metainfo/org.cyzer.gen.metainfo.xml
install -m 0644 share/icons/hicolor/scalable/apps/org.cyzer.gen.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/org.cyzer.gen.svg
cat > %{buildroot}%{_bindir}/cyzer-gen <<'LAUNCHER'
#!/bin/sh
# System launcher for the RPM layout: private libs live under
# /usr/lib64/cyzer-gen (or the arch libdir); fonts and brand mark live under
# /usr/share/cyzer-gen/{fonts,brand}.
set -eu
LIBDIR=%{_libdir}/cyzer-gen
FONTDIR=%{_datadir}/cyzer-gen/fonts
BRANDDIR=%{_datadir}/cyzer-gen/brand
LD_LIBRARY_PATH="$LIBDIR${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LD_LIBRARY_PATH
CYZER_GEN_FONT_DIR="${CYZER_GEN_FONT_DIR:-$FONTDIR}"
export CYZER_GEN_FONT_DIR
CYZER_GEN_BRAND_DIR="${CYZER_GEN_BRAND_DIR:-$BRANDDIR}"
export CYZER_GEN_BRAND_DIR
exec %{_libexecdir}/cyzer-gen/cyzer-gen "$@"
LAUNCHER
chmod 0755 %{buildroot}%{_bindir}/cyzer-gen

%files
%{_bindir}/cyzer-gen
%{_libexecdir}/cyzer-gen/cyzer-gen
%{_libdir}/cyzer-gen/libwgpu_native.so
%{_libdir}/cyzer-gen/libsodium.so.23
%{_datadir}/cyzer-gen/fonts/*.ttf
%{_datadir}/cyzer-gen/fonts/OFL-*.txt
%{_datadir}/cyzer-gen/brand/cyzer-gen-icon.rgba
%{_datadir}/applications/org.cyzer.gen.desktop
%{_datadir}/metainfo/org.cyzer.gen.metainfo.xml
%{_datadir}/icons/hicolor/scalable/apps/org.cyzer.gen.svg

%changelog
* Wed Dec 30 2026 Cyzer Gen Lab <noreply@cyzer.local> - 0.1.0-1.lab.1
- Initial Fedora RPM packaging of the native Linux Lab build.
- Bundle Inter and JetBrains Mono fonts for Android visual parity.
- Restyle shell, generator, result card, history, NIST, settings and lock screens.
