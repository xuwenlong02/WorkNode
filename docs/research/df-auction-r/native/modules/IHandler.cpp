/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80a3814
// Name: nsl::IHandler::~IHandler
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IHandler.cpp:10
// Evidence: ev_2d0e33d7d1b5d0b9bd71fc6714f39dec421d4c2bdb7846d0353fa0855bed39df
/* WARNING: Removing unreachable block (ram,0x080a382c) */
/* DWARF original prototype: void ~IHandler(IHandler * this, int __in_chrg) */

void __thiscall nsl::IHandler::~IHandler(IHandler *this,int __in_chrg)

{
  this->_vptr_IHandler = (_func_int_varargs **)&PTR___cxa_pure_virtual_0815f238;
  return;
}

// Address: 0x80a383a
// Name: nsl::IHandler::~IHandler
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IHandler.cpp:10
// Evidence: ev_3be8dbe842adb1ebb93d70f83e0ef21f98674c8f29f08a4f82406e1fa1540f85
/* DWARF original prototype: void ~IHandler(IHandler * this, int __in_chrg) */

void __thiscall nsl::IHandler::~IHandler(IHandler *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~IHandler(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x80a3858
// Name: nsl::IHandler::init
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IHandler.cpp:15
// Evidence: ev_ae3a3543833bf4f4ef9aefd8d5000e0d56b0cdabf393db943e6f0b42a4e27ebd
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void init(IHandler * this) */

void __thiscall nsl::IHandler::init(IHandler *this)

{
  TCPSendThread *pTCPSend;
  ITimeHandler *pIVar1;
  
  pTCPSend = Threads::getTCPSendThread(&pApp->super_Threads);
  setSendThread(this,pTCPSend);
  pIVar1 = IHandlers::getTimeHandler(&pApp->super_IHandlers,0);
  this->pTimeHandler = pIVar1;
  return;
}

// Address: 0x80a38a0
// Name: nsl::IHandler::setSendThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IHandler.cpp:23
// Evidence: ev_dba841daed396ec6b03549c10853cc1072351b889177c91c43a5020f103a5ef5
/* DWARF original prototype: void setSendThread(IHandler * this, TCPSendThread * pTCPSend) */

void __thiscall nsl::IHandler::setSendThread(IHandler *this,TCPSendThread *pTCPSend)

{
  this->sendTCP_ = pTCPSend;
  return;
}

// Address: 0x80a38ae
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IHandler.cpp:28
// Evidence: ev_ab51cc87fe2901d6eb4a944e85969fa783a4a93a67820915e4ddeca0c346df88
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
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
  }
  return;
}

// Address: 0x80a3970
// Name: _GLOBAL__I__ZN3nsl8IHandlerD2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IHandler.cpp:28
// Evidence: ev_5c184d19ae983528ad0bf6d5abd8d60b1db71c343fbcf999431423d2f160c12a
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl8IHandlerD2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

