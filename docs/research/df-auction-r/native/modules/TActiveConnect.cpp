/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80bcea0
// Name: nsl::ActiveConManager::CheckTheConnection
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TActiveConnect.cpp:14
// Evidence: ev_38839dbd9019c4d919feaaf09500c9811ecf1d41769c6408dcd57b2e10adf96f
/* DWARF original prototype: void CheckTheConnection(ActiveConManager * this, ConInterface *
   conInfo) */

void __thiscall
nsl::ActiveConManager::CheckTheConnection(ActiveConManager *this,ConInterface *conInfo)

{
  bool bVar1;
  TCPUser *pTVar2;
  
  do {
    pTVar2 = ConInterface::getTCPUser(conInfo);
    bVar1 = TCPUser::isDisconnected(pTVar2);
    if (bVar1) {
LAB_080bcef7:
      bVar1 = true;
    }
    else {
      pTVar2 = ConInterface::getTCPUser(conInfo);
      bVar1 = TCPUser::isAboutToDisconnect(pTVar2);
      if (bVar1) goto LAB_080bcef7;
      bVar1 = false;
    }
    if (!bVar1) {
      return;
    }
    pTVar2 = RequestConnect(this,conInfo);
    ConInterface::setTCPUser(conInfo,pTVar2);
  } while( true );
}

// Address: 0x80bcf0a
// Name: nsl::ActiveConManager::RequestConnect
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TActiveConnect.cpp:23
// Evidence: ev_fa8bfebae741cd5e1ce0ab4214e44b31d73c6041784c121f03094632cc38ca1f
/* WARNING: Type propagation algorithm not settling */
/* DWARF original prototype: TCPUser * RequestConnect(ActiveConManager * this, ConInterface *
   conInfo) */

TCPUser * __thiscall
nsl::ActiveConManager::RequestConnect(ActiveConManager *this,ConInterface *conInfo)

{
  bool bVar1;
  pair<const_int,_nsl::ConInterface*> *ppVar2;
  int iVar3;
  TCPUser *pUser;
  int iVar4;
  TCPUser *unaff_ESI;
  ConInterface **__x;
  _Base_ptr in_lock_;
  map<int,_nsl::ConInterface*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::ConInterface*>_>_>
  local_24;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock
            ((TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> *)
             &local_24._M_t._M_impl._M_header._M_parent,&this->LockInCon);
  __x = &conInfo;
                    /* try { // try from 080bcf37 to 080bcf3b has its CatchHandler @ 080bcf4f */
  std::
  queue<nsl::ConInterface*,_std::deque<nsl::ConInterface*,_std::allocator<nsl::ConInterface*>_>_>::
  push(&this->queueRequestConnect,__x);
  this->bRequestInQueue = true;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock
            ((TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> *)
             &local_24._M_t._M_impl._M_header._M_parent,(int)__x);
  do {
                    /* Unresolved local var: ConInterface * rConInfo@[???] */
    while (this->bConnectedInQueue != true) {
      if (conInfo->mIsRejected != false) {
        return (TCPUser *)0x0;
      }
      TSystem<nsl::LinuxSystem>::sleep(10);
    }
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???] */
    in_lock_ = (_Base_ptr)&this->LockOutCon;
    TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock
              ((TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> *)
               &local_24._M_t._M_impl._M_header,(TThreadLock<nsl::ThreadLock_linux> *)in_lock_);
                    /* try { // try from 080bcfb5 to 080bd0b9 has its CatchHandler @ 080bd0de */
    bVar1 = std::
            map<int,_nsl::ConInterface*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::ConInterface*>_>_>
            ::empty(&this->mapConnectedUser_);
    if (bVar1) {
      this->bConnectedInQueue = false;
      TSystem<nsl::LinuxSystem>::sleep(10);
      iVar4 = 0;
    }
    else {
                    /* Unresolved local var: TCPUserConnectMapIter iter@[???] */
      std::
      map<int,_nsl::ConInterface*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::ConInterface*>_>_>
      ::begin(&local_24);
      while( true ) {
        std::
        map<int,_nsl::ConInterface*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::ConInterface*>_>_>
        ::end((map<int,_nsl::ConInterface*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::ConInterface*>_>_>
               *)&local_24._M_t._M_impl._M_header._M_left);
        in_lock_ = (_Base_ptr)&local_24._M_t._M_impl._M_header._M_left;
        bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::ConInterface*>_>::operator!=
                          ((_Rb_tree_iterator<std::pair<const_int,_nsl::ConInterface*>_> *)&local_24
                           ,(_Rb_tree_iterator<std::pair<const_int,_nsl::ConInterface*>_> *)in_lock_
                          );
        if (!bVar1) break;
        ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::ConInterface*>_>::operator->
                           ((_Rb_tree_iterator<std::pair<const_int,_nsl::ConInterface*>_> *)
                            &local_24);
        local_24._M_t._M_impl._M_node_count = (size_t)ppVar2->second;
        iVar4 = ConInterface::getId((ConInterface *)local_24._M_t._M_impl._M_node_count);
        printf("rConInfo->getId-%d\n",iVar4);
        iVar4 = ConInterface::getId(conInfo);
        iVar3 = ConInterface::getId((ConInterface *)local_24._M_t._M_impl._M_node_count);
        if (iVar4 == iVar3) {
          pUser = ConInterface::getTCPUser((ConInterface *)local_24._M_t._M_impl._M_node_count);
          ConInterface::setTCPUser(conInfo,pUser);
          in_lock_ = (_Base_ptr)local_24._M_t._M_impl._0_4_;
          std::
          map<int,_nsl::ConInterface*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::ConInterface*>_>_>
          ::erase(&this->mapConnectedUser_,
                  (_Rb_tree_iterator<std::pair<const_int,_nsl::ConInterface*>_>)
                  local_24._M_t._M_impl._0_4_);
          unaff_ESI = ConInterface::getTCPUser(conInfo);
          iVar4 = 1;
          goto LAB_080bd0f9;
        }
        std::_Rb_tree_iterator<std::pair<const_int,_nsl::ConInterface*>_>::operator++
                  ((_Rb_tree_iterator<std::pair<const_int,_nsl::ConInterface*>_> *)
                   &local_24._M_t._M_impl._M_header._M_right,(int)&local_24);
      }
      iVar4 = 2;
    }
LAB_080bd0f9:
    TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock
              ((TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> *)
               &local_24._M_t._M_impl._M_header,(int)in_lock_);
    if (iVar4 != 0) {
      if (iVar4 == 1) {
        return unaff_ESI;
      }
      TSystem<nsl::LinuxSystem>::sleep(100);
    }
  } while( true );
}

// Address: 0x80bd134
// Name: nsl::ActiveConManager::PopRequestConnect
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TActiveConnect.cpp:78
// Evidence: ev_2a2d0da547624bea56c287b321a939919ab475f5cd4f99ff9005f2075af284ae
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: bool PopRequestConnect(ActiveConManager * this, TCPUser * *
   outConnectedUser) */

bool __thiscall
nsl::ActiveConManager::PopRequestConnect(ActiveConManager *this,TCPUser **outConnectedUser)

{
  uint uVar1;
  timeval tval;
  bool bVar2;
  DataPool *pDVar3;
  int iVar4;
  char *pcVar5;
  TraceLog *pTVar6;
  ENUM_DATA_TYPE EVar7;
  ConInterface **ppCVar8;
  size_t __in_chrg;
  undefined1 unaff_BL;
  ThreadLock *in_lock_;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_30;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_2c;
  __time_t local_28;
  __suseconds_t local_24;
  int local_20;
  ConInterface *local_1c;
  TCPSocket *local_18;
  TCPUser *local_14;
  TCPReactor *local_10;
  
                    /* Unresolved local var: ConInterface * conInfo@[???]
                       Unresolved local var: TCPSocket * sTCP@[???]
                       Unresolved local var: timeval tv@[???]
                       Unresolved local var: TCPUser * acUser@[???]
                       Unresolved local var: TCPReactor * r@[???]
                       Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???] */
  in_lock_ = &this->LockInCon;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock(&local_2c,in_lock_);
                    /* try { // try from 080bd15a to 080bd195 has its CatchHandler @ 080bd19d */
  bVar2 = std::
          queue<nsl::ConInterface*,_std::deque<nsl::ConInterface*,_std::allocator<nsl::ConInterface*>_>_>
          ::empty(&this->queueRequestConnect);
  if (!bVar2) {
    ppCVar8 = std::
              queue<nsl::ConInterface*,_std::deque<nsl::ConInterface*,_std::allocator<nsl::ConInterface*>_>_>
              ::front(&this->queueRequestConnect);
    local_1c = *ppCVar8;
    std::
    queue<nsl::ConInterface*,_std::deque<nsl::ConInterface*,_std::allocator<nsl::ConInterface*>_>_>
    ::pop(&this->queueRequestConnect);
  }
  else {
    this->bRequestInQueue = false;
    unaff_BL = 0;
  }
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_2c,(int)in_lock_);
  if (!bVar2) {
    pDVar3 = DataPools::getDataPool(&pApp->super_DataPools);
    local_18 = DataPool::createTCPSocket(pDVar3);
    bVar2 = TCPSocket::open(local_18);
    if (bVar2) {
      iVar4 = ConInterface::getPort(local_1c);
      pcVar5 = ConInterface::getIp(local_1c);
      printf("try to connect-%s, %d\n",pcVar5,iVar4);
      local_28 = 3;
      local_24 = 0;
      iVar4 = ConInterface::getPort(local_1c);
      pcVar5 = ConInterface::getIp(local_1c);
      tval.tv_usec = local_24;
      tval.tv_sec = local_28;
      bVar2 = TCPSocket::connect_nonb(local_18,pcVar5,(ushort)iVar4,tval);
      if (bVar2) {
        ConInterface::SetConnected(local_1c,true);
        iVar4 = ConInterface::getPort(local_1c);
        pcVar5 = ConInterface::getIp(local_1c);
        printf("connection success!!-%s, %d\n",pcVar5,iVar4);
        pDVar3 = DataPools::getDataPool(&pApp->super_DataPools);
        local_14 = DataPool::createTCPUser(pDVar3);
        if (local_14 == (TCPUser *)0x0) {
          TCPSocket::close(local_18);
          pDVar3 = DataPools::getDataPool(&pApp->super_DataPools);
          DataPool::destroyTCPSocket(pDVar3,local_18);
          puts("cannot create TCP USER");
          unaff_BL = 0;
        }
        else {
          TCPUser::initialize(local_14);
          TCPUser::startupAfterSetSocket(local_14);
          TCPUser::setSocket(local_14,local_18);
          TCPUser::setLastAccessTime(local_14);
          bVar2 = ConInterface::getNeedRecon(local_1c);
          TCPUser::setNeedReconnect(local_14,bVar2);
          EVar7 = ConInterface::getSendType(local_1c);
          TCPUser::setSendDataType(local_14,EVar7);
          EVar7 = ConInterface::getRecvType(local_1c);
          TCPUser::setRecvDataType(local_14,EVar7);
          uVar1 = local_14->mUserId;
          pTVar6 = G_TraceLog();
          TraceLog::sysLog(pTVar6,8,"Active Connected TCPUser id=[%d]",uVar1);
          local_10 = Reactor::getReactor(&pApp->super_Reactor);
          bVar2 = EpollReactor<nsl::TCPUser>::registHandle(local_10,local_14,5);
          if (bVar2) {
            ConInterface::setTCPUser(local_1c,local_14);
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???] */
            TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock
                      (&local_30,&this->LockOutCon);
            local_20 = ConInterface::getId(local_1c);
                    /* try { // try from 080bd4fe to 080bd52c has its CatchHandler @ 080bd52f */
            ppCVar8 = std::
                      map<int,_nsl::ConInterface*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::ConInterface*>_>_>
                      ::operator[](&this->mapConnectedUser_,&local_20);
            *ppCVar8 = local_1c;
            this->bConnectedInQueue = true;
            __in_chrg = std::
                        map<int,_nsl::ConInterface*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::ConInterface*>_>_>
                        ::size(&this->mapConnectedUser_);
            printf("con map size-%d\n");
            TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_30,__in_chrg)
            ;
            *outConnectedUser = local_14;
            unaff_BL = 1;
          }
          else {
            puts("register handle fail");
            unaff_BL = 0;
          }
        }
      }
      else {
        iVar4 = ConInterface::getPort(local_1c);
        pcVar5 = ConInterface::getIp(local_1c);
        pTVar6 = G_TraceLog();
        TraceLog::sysLog(pTVar6,7,"failed to connect remote server-ip=%s, port=%d",pcVar5,iVar4);
        TCPSocket::close(local_18);
        pDVar3 = DataPools::getDataPool(&pApp->super_DataPools);
        DataPool::destroyTCPSocket(pDVar3,local_18);
        local_1c->mIsRejected = true;
        unaff_BL = 0;
      }
    }
    else {
      puts("failed to open UDP socket port");
      pDVar3 = DataPools::getDataPool(&pApp->super_DataPools);
      DataPool::destroyTCPSocket(pDVar3,local_18);
      unaff_BL = 0;
    }
  }
  return (bool)unaff_BL;
}

// Address: 0x80bd56b
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TActiveConnect.cpp:179
// Evidence: ev_6b96cd8b647e1687617f2b884718b7a477a225a08a516299703c7ab0643ffdd9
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

// Address: 0x80bd62d
// Name: _GLOBAL__I__ZN3nsl16ActiveConManager18CheckTheConnectionEPNS_12ConInterfaceE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TActiveConnect.cpp:179
// Evidence: ev_07e9a7e53f0dc55188d51db0cdddf34da1b4c3c9d7babc03d4d35989d15c4ecc
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl16ActiveConManager18CheckTheConnectionEPNS_12ConInterfaceE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

