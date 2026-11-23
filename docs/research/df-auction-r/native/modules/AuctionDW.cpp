/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8059ca0
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/AuctionDW.cpp:16
// Evidence: ev_eaff8e5cb50da34d39f16d7fd6e015e1e4cf5b7d8595a8dad8c83d2e892aef0d
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<Auction>::sync == '\0') {
      nsl::GlobalInstance<Auction>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Auction>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Auction>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<nsl::TraceLog>::sync == '\0') {
      nsl::GlobalInstance<nsl::TraceLog>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::TraceLog>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::TraceLog>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<nsl::Script>::sync == '\0') {
      nsl::GlobalInstance<nsl::Script>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<nsl::Script>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::Script>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<Zone>::sync == '\0') {
      nsl::GlobalInstance<Zone>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Zone>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Zone>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x8059ddc
// Name: _GLOBAL__I_AuctionDW.cpp
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/AuctionDW.cpp:16
// Evidence: ev_b60daba735414b0615e7d82c4d63b62aaa712dfc939be3566d961465c38fee08
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I_AuctionDW_cpp(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

