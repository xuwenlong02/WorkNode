/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b9784
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DefGlobal.cpp:15
// Evidence: ev_023ce813dacec84b52fae32ca816739d9058e566ca3a1b9d2183e296749ee6fc
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80b97c4
// Name: _GLOBAL__I__ZN3nsl18bChangedDataForLogE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DefGlobal.cpp:15
// Evidence: ev_2dc3c9619c4d44de820ca6e374deb5b92d81aaeecbcaa703989666b28b460d8f
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl18bChangedDataForLogE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

