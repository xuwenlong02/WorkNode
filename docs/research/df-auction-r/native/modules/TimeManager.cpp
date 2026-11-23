/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80beb1c
// Name: nsl::TimeManager::TimeManager
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimeManager.cpp:12
// Evidence: ev_97e42ca4f3789a8b7f3689f7a6cc0295dd1a5202f6f5b6c65f31e21c16f70081
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void TimeManager(TimeManager * this) */

void __thiscall nsl::TimeManager::TimeManager(TimeManager *this)

{
  RBTree<int,_nsl::ITimeEntity*,_1024>::
  RBIterator<nsl::changes_meaning::RBNode<int,_nsl::ITimeEntity*,_1024>,_nsl::ITimeEntity*>::
  RBIterator(&this->iter);
                    /* try { // try from 080beb40 to 080beb44 has its CatchHandler @ 080beb89 */
  RBTree<int,_nsl::ITimeEntity*,_1024>::RBTree(&this->timePeriodMap,false);
  *(undefined4 *)&this->last_tick = 0;
  *(undefined4 *)((int)&this->last_tick + 4) = 0;
  *(undefined4 *)&this->cur_tick = 0;
  *(undefined4 *)((int)&this->cur_tick + 4) = 0;
  *(undefined4 *)&this->elapsedTick = 0;
  *(undefined4 *)((int)&this->elapsedTick + 4) = 0;
  this->mtotal_entity = 0;
  return;
}

// Address: 0x80beba4
// Name: nsl::TimeManager::insert2PeriodQueue
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimeManager.cpp:25
// Evidence: ev_9aa2d81fe870b38b418d83b24cbbe894d93df2c72812d1fbf11c40e40bd0a666
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void insert2PeriodQueue(TimeManager * this, ITimeEntity * ent) */

void __thiscall nsl::TimeManager::insert2PeriodQueue(TimeManager *this,ITimeEntity *ent)

{
  int iVar1;
  uint uVar2;
  bool bVar3;
  TraceLog *pTVar4;
  uint local_10;
  
  local_10 = ent->entNo;
  bVar3 = RBTree<int,_nsl::ITimeEntity*,_1024>::Insert(&this->timePeriodMap,(int *)&local_10,&ent);
  if (bVar3) {
    iVar1 = ent->proc_id;
    uVar2 = ent->entNo;
    pTVar4 = G_TraceLog();
    TraceLog::sysLog(pTVar4,8,"Success: ==>Insert TimeEntity!! uid=%d, pid=%d",uVar2,iVar1);
  }
  else {
    iVar1 = ent->proc_id;
    uVar2 = ent->entNo;
    pTVar4 = G_TraceLog();
    TraceLog::sysLog(pTVar4,8,"Fail: ==>Can\'t Insert TimeEntity!! uid=%d, pid=%d",uVar2,iVar1);
    iVar1 = ent->proc_id;
    uVar2 = ent->entNo;
    pTVar4 = G_TraceLog();
    TraceLog::sysLog(pTVar4,7,"Fail: ==>Can\'t Insert TimeEntity!! uid=%d, pid=%d",uVar2,iVar1);
  }
  return;
}

// Address: 0x80bec74
// Name: nsl::TimeManager::delete2PeriodQueue
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimeManager.cpp:44
// Evidence: ev_763933c82cc85d6e61021e9aaca00177b80062163f1fff76d1296ca5439d39b2
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void delete2PeriodQueue(TimeManager * this, ITimeEntity * ent) */

void __thiscall nsl::TimeManager::delete2PeriodQueue(TimeManager *this,ITimeEntity *ent)

{
  int iVar1;
  uint uVar2;
  bool bVar3;
  TraceLog *this_00;
  WorkThread *this_01;
  uint local_14;
  InternalMsg *local_10;
  
                    /* Unresolved local var: InternalMsg * pArg@[???] */
  local_14 = ent->entNo;
  bVar3 = RBTree<int,_nsl::ITimeEntity*,_1024>::Remove(&this->timePeriodMap,(int *)&local_14);
  if (!bVar3) {
    iVar1 = ent->proc_id;
    uVar2 = ent->entNo;
    this_00 = G_TraceLog();
    TraceLog::sysLog(this_00,7,"Fail: ==>Not found Time Entity entNo(%d), id(%d)",uVar2,iVar1);
  }
  ITimeEntity::setTerminated(ent);
  local_10 = ITimeEntity::getArg(ent);
  this_01 = Threads::getWorkThread(&pApp->super_Threads,local_10->workIndex);
  WorkThread::PushTransaction(this_01,&ent->super_IMessageStruct);
  return;
}

// Address: 0x80bed20
// Name: nsl::TimeManager::onTime
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimeManager.cpp:70
// Evidence: ev_734823b85c5d48158c56e9e0fb8f4c67214c69828fb7ca31f137389a62ad0c5b
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void onTime(TimeManager * this) */

void __thiscall nsl::TimeManager::onTime(TimeManager *this)

{
  int iVar1;
  uint uVar2;
  int iVar3;
  uint uVar4;
  undefined4 uVar5;
  ITimeEntity *pMessage;
  WorkThread *this_00;
  ITimeEntity **ppIVar6;
  __int64 _Var7;
  RBIterator<nsl::changes_meaning::RBNode<int,_nsl::ITimeEntity*,_1024>,_nsl::ITimeEntity*> *other;
  RBIterator<nsl::changes_meaning::RBNode<int,_nsl::ITimeEntity*,_1024>,_nsl::ITimeEntity*> local_20
  ;
  ITimeEntity *local_14;
  InternalMsg *local_10;
  
  _Var7 = ServiceFactory::getTick(pApp);
  this->cur_tick = _Var7;
  iVar1 = *(int *)((int)&this->cur_tick + 4);
  uVar2 = (uint)this->cur_tick;
  iVar3 = *(int *)((int)&this->last_tick + 4);
  uVar4 = (uint)this->last_tick;
  *(uint *)&this->elapsedTick = uVar2 - uVar4;
  *(uint *)((int)&this->elapsedTick + 4) = (iVar1 - iVar3) - (uint)(uVar2 < uVar4);
  RBTree<int,_nsl::ITimeEntity*,_1024>::InorderBegin(&local_20,&this->timePeriodMap);
  other = &local_20;
  RBTree<int,_nsl::ITimeEntity*,_1024>::
  RBIterator<nsl::changes_meaning::RBNode<int,_nsl::ITimeEntity*,_1024>,_nsl::ITimeEntity*>::
  operator=(&this->iter,other);
  RBTree<int,_nsl::ITimeEntity*,_1024>::
  RBIterator<nsl::changes_meaning::RBNode<int,_nsl::ITimeEntity*,_1024>,_nsl::ITimeEntity*>::
  ~RBIterator(&local_20,(int)other);
  while (ppIVar6 = RBTree<int,_nsl::ITimeEntity*,_1024>::
                   RBIterator<nsl::changes_meaning::RBNode<int,_nsl::ITimeEntity*,_1024>,_nsl::ITimeEntity*>
                   ::GetDataPtr(&this->iter), ppIVar6 != (ITimeEntity **)0x0) {
                    /* Unresolved local var: ITimeEntity * ent@[???] */
    ppIVar6 = RBTree<int,_nsl::ITimeEntity*,_1024>::
              RBIterator<nsl::changes_meaning::RBNode<int,_nsl::ITimeEntity*,_1024>,_nsl::ITimeEntity*>
              ::GetDataPtr(&this->iter);
    local_14 = *ppIVar6;
    uVar2 = (uint)local_14->accumulated_tick;
    iVar1 = *(int *)((int)&local_14->accumulated_tick + 4);
    iVar3 = *(int *)((int)&this->elapsedTick + 4);
    uVar4 = (uint)this->elapsedTick;
    *(uint *)&local_14->accumulated_tick = uVar4 + uVar2;
    *(uint *)((int)&local_14->accumulated_tick + 4) = iVar3 + iVar1 + (uint)CARRY4(uVar4,uVar2);
    if ((*(int *)((int)&local_14->accumulated_tick + 4) != 0) ||
       (local_14->check_period <= (uint)local_14->accumulated_tick)) {
                    /* Unresolved local var: InternalMsg * pArg@[???] */
      local_10 = ITimeEntity::getArg(local_14);
      pMessage = local_14;
      this_00 = Threads::getWorkThread(&pApp->super_Threads,local_10->workIndex);
      WorkThread::PushTransaction(this_00,&pMessage->super_IMessageStruct);
      *(undefined4 *)&local_14->accumulated_tick = 0;
      *(undefined4 *)((int)&local_14->accumulated_tick + 4) = 0;
    }
    RBTree<int,_nsl::ITimeEntity*,_1024>::
    RBIterator<nsl::changes_meaning::RBNode<int,_nsl::ITimeEntity*,_1024>,_nsl::ITimeEntity*>::
    operator++(&this->iter);
  }
  uVar5 = *(undefined4 *)((int)&this->cur_tick + 4);
  *(int *)&this->last_tick = (int)this->cur_tick;
  *(undefined4 *)((int)&this->last_tick + 4) = uVar5;
  return;
}

// Address: 0x80bee6d
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimeManager.cpp:121
// Evidence: ev_661c48fd8cd452cf2044955f22ba2289febf31d8fffa40149aec1195d224cf03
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

// Address: 0x80bef2f
// Name: _GLOBAL__I__ZN3nsl11TimeManagerC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimeManager.cpp:121
// Evidence: ev_fad68ced6d5f69b8c6f5945dfe014fdd85af4fd48979c184bf66fe1f4103acfc
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl11TimeManagerC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

