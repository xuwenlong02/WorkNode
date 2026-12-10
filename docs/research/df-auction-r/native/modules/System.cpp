/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80ada2c
// Name: nsl::LinuxSystem::sleep
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/System.cpp:8
// Evidence: ev_94e52799473f1490b2957297ab359b5b4251da8524a5967b3dfacb4fcea0917d
void nsl::LinuxSystem::sleep(int milisecond)

{
  timeval local_14 [2];
  
                    /* Unresolved local var: timeval tv@[???] */
  local_14[0].tv_sec = 0;
  local_14[0].tv_usec = milisecond * 1000;
  select(0,(fd_set *)0x0,(fd_set *)0x0,(fd_set *)0x0,local_14);
  return;
}

// Address: 0x80ada72
// Name: nsl::LinuxSystem::usleep
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/System.cpp:17
// Evidence: ev_bc3668219546d6085522e9676e1f8e9e5a403955334e4df64b49c1a52bd17f79
void nsl::LinuxSystem::usleep(int microsecond)

{
  timeval local_14 [2];
  
                    /* Unresolved local var: timeval tv@[???] */
  local_14[0].tv_sec = 0;
  local_14[0].tv_usec = microsecond;
  select(0,(fd_set *)0x0,(fd_set *)0x0,(fd_set *)0x0,local_14);
  return;
}

// Address: 0x80adab2
// Name: nsl::get_ms_tick
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/System.cpp:42
// Evidence: ev_ff2e4c30091adc2917903c0ebf3e479beec29420b8bd6738276908af7069f124
__int64 nsl::get_ms_tick(void)

{
  longlong lVar1;
  timeval local_14;
  
                    /* Unresolved local var: timeval tv@[???] */
  gettimeofday(&local_14,(__timezone_ptr_t)0x0);
  lVar1 = __udivdi3(local_14.tv_usec,local_14.tv_usec >> 0x1f,1000,0);
  return lVar1 + CONCAT44((local_14.tv_sec >> 0x1f) * 1000 +
                          (int)((ulonglong)(uint)local_14.tv_sec * 1000 >> 0x20),
                          (int)((ulonglong)(uint)local_14.tv_sec * 1000));
}

// Address: 0x80adb29
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/System.cpp:53
// Evidence: ev_af3067e4ecfd71fb63a2ca0da971713ec8ca81e74b731d2992c39a6b110898ad
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80adb69
// Name: _GLOBAL__I__ZN3nsl11LinuxSystem5sleepEi
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/System.cpp:53
// Evidence: ev_fa7cfc4521fc303d09c47799471c9aace85d790aa1b7e23fb2510d7b97d1ce6e
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl11LinuxSystem5sleepEi(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

