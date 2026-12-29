Name:           locklemur
Version:        %{app_version}
Release:        1%{?dist}
Summary:        Lock the computer when your phone moves out of Bluetooth reach
License:        GPL-3.0-or-later
URL:            https://github.com/rene-timmermans/LockLemur
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
Requires:       python3 >= 3.11
Requires:       python3-pyside6 >= 6.6
Requires:       qt6-qtbase-gui
Requires:       bluez
Requires:       systemd
Recommends:     qt6-qtwayland
%global __brp_python_bytecompile %{nil}

%description
Measures the Bluetooth signal of a paired phone and locks the session when
you walk away without locking it yourself. Counts down first and never unlocks.
The desktop interface is available in Dutch and English.

%prep
%setup -q

%install
sh packaging/stage.sh "%{buildroot}"

%files
%{_bindir}/locklemur
%{_datadir}/locklemur/
%{_datadir}/applications/LockLemur.desktop
%{_datadir}/icons/hicolor/*/apps/com.infodatek.locklemur.png
%{_docdir}/locklemur/
%license %{_datadir}/licenses/locklemur/
