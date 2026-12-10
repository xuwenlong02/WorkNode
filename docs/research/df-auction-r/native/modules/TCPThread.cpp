/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80afa58
// Name: nsl::ActiveNetClose::pushActiveClose
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPThread.cpp:19
// Evidence: ev_8ea6745e5793e2c3f050ed73972b5b443709add90fe65a0fc7fbfaab3d0a9dbc
/* DWARF original prototype: void pushActiveClose(ActiveNetClose * this, TCPUser * pUser) */

void __thiscall nsl::ActiveNetClose::pushActiveClose(ActiveNetClose *this,TCPUser *pUser)

{
  uint uVar1;
  TCPUser **ppTVar2;
  size_t sVar3;
  TraceLog *this_00;
  int __in_chrg;
  uint local_14;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_10;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???]
                       Unresolved local var: uint id@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock(&local_10,&this->mLock);
  local_14 = TCPUser::getUserId(pUser);
                    /* try { // try from 080afa93 to 080afada has its CatchHandler @ 080afadd */
  ppTVar2 = std::
            map<unsigned_int,_nsl::TCPUser*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>_>
            ::operator[](&this->activeCloseMap,&local_14);
  *ppTVar2 = pUser;
  this->bInData = true;
  sVar3 = std::
          map<unsigned_int,_nsl::TCPUser*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>_>
          ::size(&this->activeCloseMap);
  uVar1 = local_14;
  this_00 = G_TraceLog();
  __in_chrg = 7;
  TraceLog::sysLog(this_00,7,"active close push user tcpuserid :(%d) map size:(%d)",uVar1,sVar3);
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_10,__in_chrg);
  return;
}

// Address: 0x80afb0a
// Name: nsl::ActiveNetClose::onActvieClose
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPThread.cpp:41
// Evidence: ev_aa2fc1735e38d9c28b0fa1eab50263c650b88e554f0ae13d73893246558d7acc
/* DWARF original prototype: bool onActvieClose(ActiveNetClose * this, uint * outId, TCPUser * *
   outUserPtr) */

bool __thiscall
nsl::ActiveNetClose::onActvieClose(ActiveNetClose *this,uint *outId,TCPUser **outUserPtr)

{
  uint uVar1;
  undefined1 uVar2;
  bool bVar3;
  pair<const_unsigned_int,_nsl::TCPUser*> *ppVar4;
  size_t sVar5;
  TraceLog *this_00;
  uint __in_chrg;
  uint local_20;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_> local_1c;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_18;
  TCPUser *local_14;
  undefined1 local_d;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???]
                       Unresolved local var: MAP_OBJECTS_ITER iter@[???]
                       Unresolved local var: uint key@[???]
                       Unresolved local var: TCPUser * pUser@[???]
                       Unresolved local var: bool ret_val@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock(&local_18,&this->mLock);
                    /* try { // try from 080afb37 to 080afbe8 has its CatchHandler @ 080afc1b */
  std::
  map<unsigned_int,_nsl::TCPUser*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>_>
  ::begin((map<unsigned_int,_nsl::TCPUser*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>_>
           *)&local_1c);
  ppVar4 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::operator->
                     (&local_1c);
  local_20 = ppVar4->first;
  ppVar4 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::operator->
                     (&local_1c);
  local_14 = ppVar4->second;
  local_d = 0;
  __in_chrg = local_20;
  bVar3 = TCPUser::onActiveClose(local_14,local_20);
  if (bVar3) {
    std::
    map<unsigned_int,_nsl::TCPUser*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>_>
    ::erase(&this->activeCloseMap,&local_20);
    *outId = local_20;
    *outUserPtr = local_14;
    local_d = 1;
    sVar5 = std::
            map<unsigned_int,_nsl::TCPUser*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>_>
            ::size(&this->activeCloseMap);
    uVar1 = local_20;
    this_00 = G_TraceLog();
    __in_chrg = 7;
    TraceLog::sysLog(this_00,7,"onActiveClose erase tcpuserid :(%d) map size:(%d)",uVar1,sVar5);
  }
  sVar5 = std::
          map<unsigned_int,_nsl::TCPUser*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>_>
          ::size(&this->activeCloseMap);
  uVar2 = local_d;
  if (sVar5 == 0) {
    this->bInData = false;
  }
  else {
    this->bInData = true;
  }
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_18,__in_chrg);
  return (bool)uVar2;
}

// Address: 0x80afc36
// Name: nsl::TCPThread::TCPThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPThread.cpp:69
// Evidence: ev_216145e58df43b45ea834002975efb1d1eac257f18f5dd370c456875428625cd
/* DWARF original prototype: void TCPThread(TCPThread * this) */

void __thiscall nsl::TCPThread::TCPThread(TCPThread *this)

{
  Thread::Thread(&this->super_Thread);
  (this->super_Thread)._vptr_Thread = (_func_int_varargs **)&PTR__TCPThread_08160fd0;
  this->nPort_ = 0;
  return;
}

// Address: 0x80afc5c
// Name: nsl::TCPThread::loop
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPThread.cpp:75
// Evidence: ev_e6f1ecd04790880a0b8a553f41b9e62e3b424db6455001998ab5805ab012bcb4
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void loop(TCPThread * this, void * temp) */

void __thiscall nsl::TCPThread::loop(TCPThread *this,void *temp)

{
  TCPUser *pTVar1;
  bool bVar2;
  TraceLog *pTVar3;
  int iVar4;
  DataPool *this_00;
  Script *pSVar5;
  int *piVar6;
  char *pcVar7;
  ActiveConManager *pAVar8;
  uint uVar9;
  ActiveNetClose *pAVar10;
  pair<const_unsigned_int,_nsl::TCPUser*> *ppVar11;
  CommonDataPool *this_01;
  int in_GS_OFFSET;
  __int64 _Var12;
  TCPSocket local_a4;
  TCPUser *local_84;
  uint local_80;
  TCPUser *local_7c;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_> local_78;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_> local_74;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_> local_70;
  PACKET_HEADER local_6a;
  DataPool *local_58;
  EpollReactor<nsl::TCPUser> *local_54;
  TCPSendThread *local_50;
  undefined4 local_4c;
  undefined4 local_48;
  undefined4 local_44;
  undefined4 local_40;
  undefined8 local_3c;
  ushort local_32;
  TCPUser *local_30;
  undefined8 local_2c;
  uint local_24;
  int local_20;
  undefined1 local_15;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: DataPool * pPool@[???]
                       Unresolved local var: TCPReactor * r@[???]
                       Unresolved local var: TCPSendThread * tcp_send_thread_@[???]
                       Unresolved local var: PACKET_HEADER heart_beat_packet@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>
                       client_iter_begin@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>
                       client_iter_end@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>
                       client_iter@[???]
                       Unresolved local var: longlong HEART_BEAT_CHECK_INTERVAL@[???]
                       Unresolved local var: longlong HEART_BEAT_LIMIT_TIME@[???]
                       Unresolved local var: longlong last_heartbeat_check_time@[???]
                       Unresolved local var: ushort accport@[???]
                       Unresolved local var: TCPUser * sUser@[???]
                       Unresolved local var: TCPSocket listenSocket@[???] */
  puts("Start up TCPThread");
  pTVar3 = G_TraceLog();
  TraceLog::sysLog(pTVar3,8,"Start up TCPThread");
  local_58 = DataPools::getDataPool(&pApp->super_DataPools);
  local_54 = Reactor::getReactor(&pApp->super_Reactor);
  EpollReactor<nsl::TCPUser>::init(local_54,6000);
  EpollReactor<nsl::TCPUser>::startup(local_54);
  local_50 = Threads::getTCPSendThread(&pApp->super_Threads);
  memset(&local_6a,0,0x12);
  PACKET_HEADER::setCategory(&local_6a,-1);
  PACKET_HEADER::setPacketID(&local_6a,0);
  PACKET_HEADER::setSize(&local_6a,0x12);
  std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::_Rb_tree_iterator
            (&local_70);
  std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::_Rb_tree_iterator
            (&local_74);
  std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::_Rb_tree_iterator
            (&local_78);
  local_4c = 30000;
  local_48 = 0;
  local_44 = 30000;
  local_40 = 0;
  local_3c = ServiceFactory::getTick(pApp);
  iVar4 = getPort(this);
  local_32 = (ushort)iVar4;
  this_00 = DataPools::getDataPool(&pApp->super_DataPools);
  local_30 = DataPool::createTCPUser(this_00);
  TCPSocket::TCPSocket(&local_a4);
                    /* try { // try from 080afdcc to 080b027b has its CatchHandler @ 080b0288 */
  bVar2 = TCPSocket::open(&local_a4);
  if (!bVar2) {
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,0,"Fail to open socket");
    goto LAB_080b0266;
  }
  pSVar5 = G_Script();
  iVar4 = Script::findIntValue(pSVar5,0,4);
  if (iVar4 != 0x5209) {
    bVar2 = TCPSocket::bind(&local_a4,local_32,false);
    if (!bVar2) {
      piVar6 = __errno_location();
      pcVar7 = strerror(*piVar6);
      pTVar3 = G_TraceLog();
      TraceLog::sysLog(pTVar3,0,"Fail to bind listen : reason=%s",pcVar7);
      goto LAB_080b0266;
    }
    bVar2 = TCPSocket::listen(&local_a4,0x400);
    if (!bVar2) {
      pTVar3 = G_TraceLog();
      TraceLog::sysLog(pTVar3,0,"Fail to Create AcceptThread");
      goto LAB_080b0266;
    }
  }
  TCPUser::setSocket(local_30,&local_a4);
  pSVar5 = G_Script();
  iVar4 = Script::findIntValue(pSVar5,0,4);
  if ((iVar4 == 0x5209) ||
     (bVar2 = EpollReactor<nsl::TCPUser>::registListenHandle(local_54,local_30), bVar2)) {
    do {
      do {
                    /* Unresolved local var: longlong now_time@[???]
                       Unresolved local var: longlong loopgap@[???] */
        ServiceFactory::setTick(pApp);
        EpollReactor<nsl::TCPUser>::handleEvents(local_54,3,local_58);
        pAVar8 = IActiveConManager::getActiveConManager(&pApp->super_IActiveConManager);
        bVar2 = ActiveConManager::isRequestInQueue(pAVar8);
        if (bVar2) {
                    /* Unresolved local var: TCPUser * active_connect_user@[???] */
          local_7c = (TCPUser *)0x0;
          pAVar8 = IActiveConManager::getActiveConManager(&pApp->super_IActiveConManager);
          ActiveConManager::PopRequestConnect(pAVar8,&local_7c);
          pTVar1 = local_7c;
          if (local_7c != (TCPUser *)0x0) {
            uVar9 = TCPUser::getUserId(local_7c);
            EpollReactor<nsl::TCPUser>::addConnectedUser(local_54,uVar9,pTVar1,true);
          }
        }
        if (is_config_changed != false) {
                    /* Unresolved local var: bool ret@[???] */
          pSVar5 = G_Script();
          local_15 = Script::load(pSVar5,configpath);
          if ((bool)local_15) {
            printf("Reloading script file : %s\n",configpath);
          }
          else {
            printf("Can\'t open script file : %s\n",configpath);
          }
          pSVar5 = G_Script();
          Script::get_sections(pSVar5);
          is_config_changed = false;
          is_config_reloaded = true;
        }
        pAVar10 = G_ActiveNetClose();
        bVar2 = ActiveNetClose::isInData(pAVar10);
        if (bVar2) {
                    /* Unresolved local var: uint active_close_user_id@[???]
                       Unresolved local var: TCPUser * active_close_user@[???] */
          local_84 = (TCPUser *)0x0;
          pAVar10 = G_ActiveNetClose();
          ActiveNetClose::onActvieClose(pAVar10,&local_80,&local_84);
          uVar9 = local_80;
          if (local_84 != (TCPUser *)0x0) {
            pTVar3 = G_TraceLog();
            TraceLog::sysLog(pTVar3,5,"active close, tcpuserid(%d)",uVar9);
            EpollReactor<nsl::TCPUser>::delConnectedUser(local_54,local_80,local_84);
          }
        }
        _Var12 = ServiceFactory::getTick(pApp);
        local_2c._0_4_ = (uint)_Var12;
        local_2c._4_4_ = (int)(_Var12 >> 0x20);
        local_24 = (uint)local_2c - (uint)local_3c;
        local_20 = (local_2c._4_4_ - local_3c._4_4_) - (uint)((uint)local_2c < (uint)local_3c);
        local_2c = _Var12;
      } while ((local_20 < 0) || ((local_20 < 1 && (local_24 < 0x7531))));
      local_3c = _Var12;
      EpollReactor<nsl::TCPUser>::GetConnectedUsersIter(local_54,&local_70,&local_74,true);
      local_78._M_node = local_70._M_node;
      while (bVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::
                     operator!=(&local_78,&local_74), bVar2) {
        if (local_50 == (TCPSendThread *)0x0) {
LAB_080b016e:
          bVar2 = false;
        }
        else {
          ppVar11 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::
                    operator->(&local_78);
          bVar2 = TCPUser::isAboutToDisconnect(ppVar11->second);
          if (bVar2) goto LAB_080b016e;
          bVar2 = true;
        }
        if (bVar2) {
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
          ppVar11 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::
                    operator->(&local_78);
          pTVar1 = ppVar11->second;
          this_01 = DataPools::getCommonDataPool(&pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4))
          ;
          local_14 = CommonDataPool::getSendMessage(this_01,pTVar1);
          local_10 = Message::getCellFromMessage(local_14);
          CMsgCell::operator<<(local_10,&local_6a);
          CMsgCell::PAD(local_10);
          TCPSendThread::PushSendMsg(local_50,local_14);
          iVar4 = EpollReactor<nsl::TCPUser>::GetServerUserCount(local_54);
          ppVar11 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::
                    operator->(&local_78);
          uVar9 = TCPUser::getUserId(ppVar11->second);
          pTVar3 = G_TraceLog();
          TraceLog::sysLog(pTVar3,5,"heartbeat SEND, server(%d) reactor-servermapsize(%d)",uVar9,
                           iVar4);
        }
        std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::TCPUser*>_>::operator++(&local_78)
        ;
      }
    } while( true );
  }
  pTVar3 = G_TraceLog();
  TraceLog::sysLog(pTVar3,0,"Fail to regist socket");
LAB_080b0266:
  EpollReactor<nsl::TCPUser>::shutdown(local_54);
  Thread::setTerminated(&this->super_Thread);
                    /* WARNING: Subroutine does not return */
  exit(1);
}

// Address: 0x80b02a6
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPThread.cpp:297
// Evidence: ev_7fe3fb763ddbfc57f9a9abb72af4234344a8a68b0dd853cc0ce9c15564379fb9
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<nsl::Script>::sync == '\0') {
      nsl::GlobalInstance<nsl::Script>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<nsl::Script>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::Script>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<nsl::TraceLog>::sync == '\0') {
      nsl::GlobalInstance<nsl::TraceLog>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::TraceLog>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::TraceLog>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<nsl::ActiveNetClose>::sync == '\0') {
      nsl::GlobalInstance<nsl::ActiveNetClose>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::ActiveNetClose>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::ActiveNetClose>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x80b03a5
// Name: _GLOBAL__I__ZN3nsl14ActiveNetClose15pushActiveCloseEPNS_7TCPUserE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPThread.cpp:297
// Evidence: ev_7d1000ac188649d0ac09cd16f820762a00a325ceefebfeab8e4612253183c534
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl14ActiveNetClose15pushActiveCloseEPNS_7TCPUserE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

