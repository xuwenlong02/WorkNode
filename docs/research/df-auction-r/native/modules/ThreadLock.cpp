/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b3b68
// Name: nsl::ThreadLock_linux::ThreadLock_linux
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/ThreadLock.cpp:8
// Evidence: ev_bde3d8a074be8a2ec55f3e0dd6e630ad786e514b02a11ff60fa025ff39c4a19b
/* DWARF original prototype: void ThreadLock_linux(ThreadLock_linux * this) */

void __thiscall nsl::ThreadLock_linux::ThreadLock_linux(ThreadLock_linux *this)

{
  uint uVar1;
  uint local_24 [5];
  anon_union_4_2_9a799d16_for___pthread_mutex_s_6 local_10;
  
                    /* Unresolved local var: pthread_mutex_t h@[???] */
  uVar1 = 0;
  do {
    *(undefined4 *)((int)local_24 + uVar1) = 0;
    uVar1 = uVar1 + 4;
  } while (uVar1 < 0x18);
  local_24[3] = 2;
  (this->handle_).__data.__lock = local_24[0];
  (this->handle_).__data.__count = local_24[1];
  (this->handle_).__data.__owner = local_24[2];
  (this->handle_).__data.__kind = 2;
  (this->handle_).__data.__nusers = local_24[4];
  (this->handle_).__data.field_5 = local_10;
  pthread_mutex_init((pthread_mutex_t *)this,(pthread_mutexattr_t *)0x0);
  return;
}

// Address: 0x80b3bd8
// Name: nsl::ThreadLock_linux::~ThreadLock_linux
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/ThreadLock.cpp:15
// Evidence: ev_f6c2f4a82d878b0626fa36513653f8020bf653847619ba026d360aac8e0cfb8f
/* DWARF original prototype: void ~ThreadLock_linux(ThreadLock_linux * this, int __in_chrg) */

void __thiscall nsl::ThreadLock_linux::~ThreadLock_linux(ThreadLock_linux *this,int __in_chrg)

{
  pthread_mutex_destroy((pthread_mutex_t *)this);
  return;
}

// Address: 0x80b3beb
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/ThreadLock.cpp:34
// Evidence: ev_8951973b658cc99137ca0bb408e71c922a6b22c4ac60298a75929ddc59fa0539
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80b3c2b
// Name: _GLOBAL__I__ZN3nsl16ThreadLock_linuxC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/ThreadLock.cpp:34
// Evidence: ev_5a61625cbec77ed25ea5d1dd0ed5d27824b00fc27bef6bf0d9b66b36d6f0a162
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl16ThreadLock_linuxC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

