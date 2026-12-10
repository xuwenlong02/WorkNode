/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80ad9c4
// Name: nsl::SocketSystemLinux::startup
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SocketSystem.cpp:25
// Evidence: ev_b4ab1c8e26cb55169618f81654aa0b5f2f3e59c0327e517c34725ee8d3ffad54
void nsl::SocketSystemLinux::startup(void)

{
  return;
}

// Address: 0x80ad9ca
// Name: nsl::SocketSystemLinux::shutdown
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SocketSystem.cpp:29
// Evidence: ev_dee31eee92240c7f8eb5b28673ee034fcf2a00a1394b18936b6908bc08865d50
void nsl::SocketSystemLinux::shutdown(void)

{
  return;
}

// Address: 0x80ad9cf
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SocketSystem.cpp:34
// Evidence: ev_3db476099c44fae764dbbadabc5db9dc8bb68fbd050f263d3ec592370b23e6ba
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80ada0f
// Name: _GLOBAL__I__ZN3nsl17SocketSystemLinux7startupEv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SocketSystem.cpp:34
// Evidence: ev_9501efcd715c808ac303763611154fb576424c0246bf76d0e13ffbe88278afaf
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl17SocketSystemLinux7startupEv(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

