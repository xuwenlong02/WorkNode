/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b2054
// Name: nsl::TCPUser::TCPUser
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:28
// Evidence: ev_c7a74b25845d1c6f41b4fa7cc75d59746673c228fdbdee182f94496daf9631ee
/* DWARF original prototype: void TCPUser(TCPUser * this) */

void __thiscall nsl::TCPUser::TCPUser(TCPUser *this)

{
  Script *pSVar1;
  int iVar2;
  int queueSize;
  
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::deque(&this->wouldBlockQueue);
                    /* try { // try from 080b2073 to 080b2077 has its CatchHandler @ 080b21ab */
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::deque(&this->mSendMessageQueue);
                    /* try { // try from 080b2078 to 080b20cc has its CatchHandler @ 080b2193 */
  pSVar1 = G_Script();
  iVar2 = Script::findIntValue(pSVar1,0,0xd);
  pSVar1 = G_Script();
  queueSize = Script::findIntValue(pSVar1,0,0xc);
  RecvBuffer::RecvBuffer(&this->mRecvBuffer,queueSize,iVar2);
                    /* try { // try from 080b20d8 to 080b20dc has its CatchHandler @ 080b2179 */
  TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&this->mPendingSendLock);
  this->bDisconnected_ = false;
  this->bAboutToDisconnect_ = false;
  user_count = user_count + 1;
  this->mUserId = user_count;
  this->pSession = (ISession *)0x0;
  this->mbBindedSession = false;
  this->mPendingWork = 0;
  this->mPendingSend = 0;
                    /* try { // try from 080b2132 to 080b214e has its CatchHandler @ 080b215f */
  pSVar1 = G_Script();
  iVar2 = Script::findIntValue(pSVar1,0,0xd);
  this->mMaxPacketSize = iVar2;
  return;
}

// Address: 0x80b21ca
// Name: nsl::TCPUser::~TCPUser
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:49
// Evidence: ev_d4da6c4aa8cbd9b4567f967fd8b0e1a5804cf0bfbaacb5791e1aa627e80fbd4c
/* DWARF original prototype: void ~TCPUser(TCPUser * this, int __in_chrg) */

void __thiscall nsl::TCPUser::~TCPUser(TCPUser *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
                    /* try { // try from 080b21dd to 080b21e1 has its CatchHandler @ 080b21e4 */
  TThreadLock<nsl::ThreadLock_linux>::~TThreadLock(&this->mPendingSendLock,in_stack_ffffffe8);
                    /* try { // try from 080b2209 to 080b220d has its CatchHandler @ 080b2210 */
  RecvBuffer::~RecvBuffer(&this->mRecvBuffer,in_stack_ffffffe8);
                    /* try { // try from 080b2231 to 080b2235 has its CatchHandler @ 080b2238 */
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::~deque
            (&this->mSendMessageQueue,in_stack_ffffffe8);
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::~deque
            (&this->wouldBlockQueue,in_stack_ffffffe8);
  return;
}

// Address: 0x80b226c
// Name: nsl::TCPUser::initialize
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:55
// Evidence: ev_3889dcae7cc71f544e2f630944221d54a80d792cdc056808c00154c721256eef
/* DWARF original prototype: void initialize(TCPUser * this) */

void __thiscall nsl::TCPUser::initialize(TCPUser *this)

{
  this->bDisconnected_ = false;
  this->bAboutToDisconnect_ = false;
  this->mbSending = false;
  *(undefined4 *)&this->DisLast_ = 0;
  *(undefined4 *)((int)&this->DisLast_ + 4) = 0;
  this->m_PosByWouldBlock = 0;
  this->m_SizeByWouldBlock = 0;
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::clear(&this->wouldBlockQueue);
  this->pSession = (ISession *)0x0;
  this->mbBindedSession = false;
  this->mbPassiveCloseSyncByWorker = false;
  this->mbActiveCloseSyncByWorker = false;
  this->pmWorkThread = (WorkThread *)0x0;
  setLastAccessTime(this);
  return;
}

// Address: 0x80b22f6
// Name: nsl::TCPUser::shutdown
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:84
// Evidence: ev_d6a5431229049e8c34ec716fd64c3db4443bb9fcafdd882217f0d883785ff771
/* DWARF original prototype: void shutdown(TCPUser * this) */

void __thiscall nsl::TCPUser::shutdown(TCPUser *this)

{
  this->bDisconnected_ = false;
  this->bAboutToDisconnect_ = false;
  return;
}

// Address: 0x80b230a
// Name: nsl::TCPUser::setSession
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:91
// Evidence: ev_e1f918af77b8728833c802bb56ff2de04165fa06d55aabf96b4285d36c034f11
/* DWARF original prototype: void setSession(TCPUser * this, ISession * pSession_) */

void __thiscall nsl::TCPUser::setSession(TCPUser *this,ISession *pSession_)

{
  this->pSession = pSession_;
  return;
}

// Address: 0x80b2318
// Name: nsl::TCPUser::getSession
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:97
// Evidence: ev_fb12a958f32a7285d31e4d8ed713bfac1b529092afb9e82fbb2e8c711e088039
/* DWARF original prototype: ISession * getSession(TCPUser * this) */

ISession * __thiscall nsl::TCPUser::getSession(TCPUser *this)

{
  return this->pSession;
}

// Address: 0x80b2324
// Name: nsl::TCPUser::setSendDataType
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:103
// Evidence: ev_ae18a18e4e2eb167b2af779b11d2c6116ca350859c81e7d5b092509ae185d916
/* DWARF original prototype: void setSendDataType(TCPUser * this, ENUM_DATA_TYPE Type) */

void __thiscall nsl::TCPUser::setSendDataType(TCPUser *this,ENUM_DATA_TYPE Type)

{
  this->mSendDataType = Type;
  return;
}

// Address: 0x80b2332
// Name: nsl::TCPUser::getSendDataType
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:109
// Evidence: ev_79cec8854e0b5d1218cfde643f318ae07df303d92a3a579ef913d64ea19721e3
/* DWARF original prototype: ENUM_DATA_TYPE getSendDataType(TCPUser * this) */

ENUM_DATA_TYPE __thiscall nsl::TCPUser::getSendDataType(TCPUser *this)

{
  return this->mSendDataType;
}

// Address: 0x80b233c
// Name: nsl::TCPUser::setRecvDataType
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:115
// Evidence: ev_62f6bd1814b5a279fe783adbcceb6ea83b56bd51155483136c517119e23658ea
/* DWARF original prototype: void setRecvDataType(TCPUser * this, ENUM_DATA_TYPE Type) */

void __thiscall nsl::TCPUser::setRecvDataType(TCPUser *this,ENUM_DATA_TYPE Type)

{
  this->mRecvDataType = Type;
  return;
}

// Address: 0x80b234a
// Name: nsl::TCPUser::getRecvDataType
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:121
// Evidence: ev_9778d745e5c32b81d8dec7d58fa7f6605b68b4a6a2aeabbd40cb525b151c8ead
/* DWARF original prototype: ENUM_DATA_TYPE getRecvDataType(TCPUser * this) */

ENUM_DATA_TYPE __thiscall nsl::TCPUser::getRecvDataType(TCPUser *this)

{
  return this->mRecvDataType;
}

// Address: 0x80b2356
// Name: nsl::TCPUser::setSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:127
// Evidence: ev_ae847cb06f141512e5bfffda126231c3b9290ed63c94cea34ea086f850c3ecca
/* DWARF original prototype: void setSocket(TCPUser * this, TCPSocket * s) */

void __thiscall nsl::TCPUser::setSocket(TCPUser *this,TCPSocket *s)

{
  this->pSock_ = s;
  return;
}

// Address: 0x80b2364
// Name: nsl::TCPUser::getSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:133
// Evidence: ev_c67305ff1abfe7b0a287ec3613a5b1ee016d42b1d7118a5289bdd7bbf89c7807
/* DWARF original prototype: TCPSocket * getSocket(TCPUser * this) */

TCPSocket * __thiscall nsl::TCPUser::getSocket(TCPUser *this)

{
  return this->pSock_;
}

// Address: 0x80b2370
// Name: nsl::TCPUser::getHandle
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:139
// Evidence: ev_4d420968f90b62e67e1d5b445e7d4ef7a18749e4aa9ced61e38b9af995427917
/* DWARF original prototype: SOCKET getHandle(TCPUser * this) */

SOCKET __thiscall nsl::TCPUser::getHandle(TCPUser *this)

{
  SOCKET SVar1;
  
  SVar1 = TCPSocket::getHandle(this->pSock_);
  return SVar1;
}

// Address: 0x80b2386
// Name: nsl::TCPUser::setNeedReconnect
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:145
// Evidence: ev_2188d255afe7def396a6e8f28ee97075bf06a523b283d2c4b35c7fd37bfc856b
/* DWARF original prototype: void setNeedReconnect(TCPUser * this, bool bReconnect) */

void __thiscall nsl::TCPUser::setNeedReconnect(TCPUser *this,bool bReconnect)

{
  this->needReconnect_ = bReconnect;
  return;
}

// Address: 0x80b239e
// Name: nsl::TCPUser::getNeedReconnect
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:151
// Evidence: ev_9cdcb03a5de99660dd067b5c9c04152c379a0c8119d61449c031a77986a6f420
/* DWARF original prototype: bool getNeedReconnect(TCPUser * this) */

bool __thiscall nsl::TCPUser::getNeedReconnect(TCPUser *this)

{
  return this->needReconnect_;
}

// Address: 0x80b23aa
// Name: nsl::TCPUser::IncPendingWorkNum
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:157
// Evidence: ev_918de50cb232f9aa9a357970a2304f46d9eae2d864d99acffd12744c4f3a9465
/* DWARF original prototype: void IncPendingWorkNum(TCPUser * this) */

void __thiscall nsl::TCPUser::IncPendingWorkNum(TCPUser *this)

{
  this->mPendingWork = this->mPendingWork + 1;
  return;
}

// Address: 0x80b23c4
// Name: nsl::TCPUser::DecPendingWorkNum
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:168
// Evidence: ev_34adc732bd1c0232650497e249f11c5376620d67a21338b5da29e7bbf964a687
/* DWARF original prototype: void DecPendingWorkNum(TCPUser * this) */

void __thiscall nsl::TCPUser::DecPendingWorkNum(TCPUser *this)

{
  if (this->mPendingWork != 0) {
    this->mPendingWork = this->mPendingWork - 1;
  }
  return;
}

// Address: 0x80b23ec
// Name: nsl::TCPUser::IncPendingSendNum
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:181
// Evidence: ev_969d2461efd6fb9e7b17115aed62c3708c090cde2c47f5bdf58268a96ab60d0d
/* DWARF original prototype: void IncPendingSendNum(TCPUser * this) */

void __thiscall nsl::TCPUser::IncPendingSendNum(TCPUser *this)

{
  this->mPendingSend = this->mPendingSend + 1;
  return;
}

// Address: 0x80b2406
// Name: nsl::TCPUser::DecPendingSendNum
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:192
// Evidence: ev_d74f2f36b5a498d94dd941c59e8c9d07d4339d68a7a3830b73d5567a33cca9c0
/* DWARF original prototype: void DecPendingSendNum(TCPUser * this) */

void __thiscall nsl::TCPUser::DecPendingSendNum(TCPUser *this)

{
  if (this->mPendingSend != 0) {
    this->mPendingSend = this->mPendingSend - 1;
  }
  return;
}

// Address: 0x80b242e
// Name: nsl::TCPUser::setBindedSession
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:207
// Evidence: ev_82b74ab3993510ef192cbf52d754e6a361b94190e0dc5e02470779907e8bf8cf
/* DWARF original prototype: void setBindedSession(TCPUser * this, bool value) */

void __thiscall nsl::TCPUser::setBindedSession(TCPUser *this,bool value)

{
  this->mbBindedSession = value;
  return;
}

// Address: 0x80b244a
// Name: nsl::TCPUser::SetSending
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:213
// Evidence: ev_e563781515aa43a99d9444587e3775449d7912740c35e71c01dc626a2f6597a2
/* DWARF original prototype: void SetSending(TCPUser * this, bool isSending) */

void __thiscall nsl::TCPUser::SetSending(TCPUser *this,bool isSending)

{
  this->mbSending = isSending;
  return;
}

// Address: 0x80b2466
// Name: nsl::TCPUser::IsSending
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:218
// Evidence: ev_ad4b20e8d484b87b545575411f8549c0083b606731730f6ce50b48e134954d9a
/* DWARF original prototype: bool IsSending(TCPUser * this) */

bool __thiscall nsl::TCPUser::IsSending(TCPUser *this)

{
  undefined1 uVar1;
  
  if (this->mPendingSend == 0) {
    uVar1 = this->mbSending;
  }
  else {
    uVar1 = 1;
  }
  return (bool)uVar1;
}

// Address: 0x80b248a
// Name: nsl::TCPUser::SetWorking
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:225
// Evidence: ev_796913e3c1eae40420370fbf376bd4faff46fa2579c9d507b98f872a6a1260df
/* DWARF original prototype: void SetWorking(TCPUser * this, bool isWorking) */

void __thiscall nsl::TCPUser::SetWorking(TCPUser *this,bool isWorking)

{
  this->mbWorking = isWorking;
  return;
}

// Address: 0x80b24a6
// Name: nsl::TCPUser::IsWorking
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:230
// Evidence: ev_3548b3f077a52e2a67502df22229886c3878c3eede1f5f2d67bbb8a11f65fd4f
/* DWARF original prototype: bool IsWorking(TCPUser * this) */

bool __thiscall nsl::TCPUser::IsWorking(TCPUser *this)

{
  undefined1 uVar1;
  
  if (this->mPendingWork == 0) {
    uVar1 = this->mbWorking;
  }
  else {
    uVar1 = 1;
  }
  return (bool)uVar1;
}

// Address: 0x80b24ca
// Name: nsl::TCPUser::isAboutToDisconnect
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:237
// Evidence: ev_796dcf1374e44e20760a33b5521be714d4105548c456581038aaa5a48ddbb122
/* DWARF original prototype: bool isAboutToDisconnect(TCPUser * this) */

bool __thiscall nsl::TCPUser::isAboutToDisconnect(TCPUser *this)

{
  return this->bAboutToDisconnect_;
}

// Address: 0x80b24d6
// Name: nsl::TCPUser::isDisconnected
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:243
// Evidence: ev_005225588fc6e2a6d7320e7250c4fe680ab86a6b265e2e8ee43508bc3a30e8d5
/* DWARF original prototype: bool isDisconnected(TCPUser * this) */

bool __thiscall nsl::TCPUser::isDisconnected(TCPUser *this)

{
  return this->bDisconnected_;
}

// Address: 0x80b24e2
// Name: nsl::TCPUser::postDisconnected
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:249
// Evidence: ev_04d78495ba2d27f0fd46551a7a59afe51043cd13443a83b96d9cacbfa00d658d
/* DWARF original prototype: void postDisconnected(TCPUser * this, int nReason) */

void __thiscall nsl::TCPUser::postDisconnected(TCPUser *this,int nReason)

{
  TraceLog *this_00;
  
  this->bAboutToDisconnect_ = true;
  this_00 = G_TraceLog();
  TraceLog::sysLog(this_00,3,"In postDisconnected =\'%d\'",nReason);
  this->nReason_ = nReason;
  return;
}

// Address: 0x80b251e
// Name: nsl::TCPUser::startupAfterSetSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:261
// Evidence: ev_0fde12b8e01bf34f8bb4b9f60920604b245e5148c7640eca0a6365ef4bc69b9f
/* DWARF original prototype: void startupAfterSetSocket(TCPUser * this) */

void __thiscall nsl::TCPUser::startupAfterSetSocket(TCPUser *this)

{
  this->bDisconnected_ = false;
  this->bAboutToDisconnect_ = false;
  return;
}

// Address: 0x80b2532
// Name: nsl::TCPUser::setLastAccessTime
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:268
// Evidence: ev_fb476a2c5c642c90cacc9e7e872d02516d81458b73666ff3b9dcf9d1f4b83fb1
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void setLastAccessTime(TCPUser * this) */

void __thiscall nsl::TCPUser::setLastAccessTime(TCPUser *this)

{
  __int64 _Var1;
  
  _Var1 = ServiceFactory::getTick(pApp);
  this->tickLast_ = _Var1;
  return;
}

// Address: 0x80b2550
// Name: nsl::TCPUser::getLastAccessTime
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:274
// Evidence: ev_38367da20104caef1cbb5b4b38b331a9cd5d650e492d9e85ed258fa3b6847439
/* DWARF original prototype: __int64 getLastAccessTime(TCPUser * this) */

__int64 __thiscall nsl::TCPUser::getLastAccessTime(TCPUser *this)

{
  return this->tickLast_;
}

// Address: 0x80b255e
// Name: nsl::TCPUser::onError
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:280
// Evidence: ev_d6ba0ea711e414cff491bb6b4508b6ced8daba779395c1a8dfbc076c7ee07ca7
/* DWARF original prototype: void onError(TCPUser * this) */

void __thiscall nsl::TCPUser::onError(TCPUser *this)

{
  onPassiveClose(this,"TCPUser.cpp",0x11a);
  return;
}

// Address: 0x80b2582
// Name: nsl::TCPUser::isPassiveCloseSyncByWorker
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:287
// Evidence: ev_7f3b86b1b2e062957ca8515a1be5bcfeeb7525c46c6f420f89102f9309649d52
/* DWARF original prototype: bool isPassiveCloseSyncByWorker(TCPUser * this) */

bool __thiscall nsl::TCPUser::isPassiveCloseSyncByWorker(TCPUser *this)

{
  return this->mbPassiveCloseSyncByWorker;
}

// Address: 0x80b258e
// Name: nsl::TCPUser::setPassiveSyncByWorker
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:293
// Evidence: ev_3806313ebc212c7dcd42d0bad7dfffc227ab163400a9ac953e6be8a86aaa7d8c
/* DWARF original prototype: void setPassiveSyncByWorker(TCPUser * this, bool value) */

void __thiscall nsl::TCPUser::setPassiveSyncByWorker(TCPUser *this,bool value)

{
  this->mbPassiveCloseSyncByWorker = value;
  return;
}

// Address: 0x80b25a6
// Name: nsl::TCPUser::isActiveCloseSyncByWorker
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:299
// Evidence: ev_0b5d973d9bb522e54b8f035130d60407597ff1add96100f8c4e5cc4c5bb56ea6
/* DWARF original prototype: bool isActiveCloseSyncByWorker(TCPUser * this) */

bool __thiscall nsl::TCPUser::isActiveCloseSyncByWorker(TCPUser *this)

{
  return this->mbActiveCloseSyncByWorker;
}

// Address: 0x80b25b2
// Name: nsl::TCPUser::setActiveSyncByWorker
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:305
// Evidence: ev_0a910ec9d9c8a5dbb029fc7d1dc5744c21f2d96f916af324774dae2840550f52
/* DWARF original prototype: void setActiveSyncByWorker(TCPUser * this, bool value) */

void __thiscall nsl::TCPUser::setActiveSyncByWorker(TCPUser *this,bool value)

{
  this->mbActiveCloseSyncByWorker = value;
  return;
}

// Address: 0x80b25ca
// Name: nsl::TCPUser::onPassiveClose
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:311
// Evidence: ev_8f6a430c72861d73d8e64d5928728298b4a95657c28c9bcc2f6279659a893e29
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: bool onPassiveClose(TCPUser * this, char * file, int line) */

bool __thiscall nsl::TCPUser::onPassiveClose(TCPUser *this,char *file,int line)

{
  bool bVar1;
  bool bVar2;
  bool bVar3;
  bool bVar4;
  DataPool *pDVar5;
  uint uVar6;
  TraceLog *pTVar7;
  
  pDVar5 = DataPools::getDataPool(&pApp->super_DataPools);
  uVar6 = DataPool::GetTcpUserCount(pDVar5);
  pTVar7 = G_TraceLog();
  TraceLog::sysLog(pTVar7,3,"call onPassiveClose : \'%s\', \'%d\'\tTotal Con = %d",file,line,uVar6);
  bVar2 = isBindedSession(this);
  bVar3 = isPassiveCloseSyncByWorker(this);
  bVar4 = this->bDisconnected_;
  bVar1 = this->bAboutToDisconnect_;
  pTVar7 = G_TraceLog();
  TraceLog::sysLog(pTVar7,3,
                   "bAboutToDisconnect_=%d, bDisconnected_=%d, getSession=%x, isSyncByWorker=%d, isBindedSession=%d"
                   ,(uint)bVar1,(uint)bVar4,this,(uint)bVar3,(uint)bVar2);
  if (this->bAboutToDisconnect_ != true) {
    this->bAboutToDisconnect_ = true;
  }
  if (this->bDisconnected_ == false) {
    bVar4 = IsSending(this);
    if ((bVar4) || (bVar4 = IsWorking(this), bVar4)) {
      bVar4 = false;
    }
    else {
      bVar4 = true;
    }
    if (!bVar4) {
      pTVar7 = G_TraceLog();
      TraceLog::sysLog(pTVar7,0,"onPassiveClose(): mPendingSendNum not 0");
    }
    else {
      pDVar5 = DataPools::getDataPool(&pApp->super_DataPools);
      DataPool::destroyTCPUser(pDVar5,this);
    }
    return bVar4;
  }
  return true;
}

// Address: 0x80b2732
// Name: nsl::TCPUser::onActiveClose
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:370
// Evidence: ev_87c519349ead95e4927dbd15749051660981dff501e009e0d5022a4a708d0c43
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: bool onActiveClose(TCPUser * this, uint key) */

bool __thiscall nsl::TCPUser::onActiveClose(TCPUser *this,uint key)

{
  bool bVar1;
  bool bVar2;
  bool bVar3;
  bool bVar4;
  TraceLog *pTVar5;
  uint uVar6;
  uint uVar7;
  ISession *pIVar8;
  DataPool *this_00;
  
  pTVar5 = G_TraceLog();
  TraceLog::sysLog(pTVar5,0,"call onActiveClose");
  uVar6 = GetPendingWorkNum(this);
  uVar7 = GetPendingSendNum(this);
  bVar1 = isBindedSession(this);
  bVar2 = isActiveCloseSyncByWorker(this);
  pIVar8 = getSession(this);
  bVar3 = this->bDisconnected_;
  bVar4 = this->bAboutToDisconnect_;
  pTVar5 = G_TraceLog();
  TraceLog::sysLog(pTVar5,5,
                   "bAboutToDisconnect_=%d, bDisconnected_=%d, getSession=%x, isSyncByWorker=%d, isBindedSession=%d, pending send num=%d, pending work num=%d"
                   ,(uint)bVar4,(uint)bVar3,pIVar8,(uint)bVar2,(uint)bVar1,uVar7,uVar6);
  bVar3 = ddebug < 0x14;
  ddebug = ddebug + 1;
  if (bVar3) {
    puts("call onActiveClose");
    bVar3 = isBindedSession(this);
    bVar4 = isActiveCloseSyncByWorker(this);
    pIVar8 = getSession(this);
    printf("bAboutToDisconnect_=%d, bDisconnected_=%d, getSession=%p, isSyncByWorker=%d, isBindedSession=%d\n"
           ,(uint)this->bAboutToDisconnect_,(uint)this->bDisconnected_,pIVar8,(uint)bVar4,
           (uint)bVar3);
  }
  if (this->mUserId == key) {
    if (this->bAboutToDisconnect_ != true) {
      this->bAboutToDisconnect_ = true;
    }
    if (this->bDisconnected_ == false) {
      this_00 = DataPools::getDataPool(&pApp->super_DataPools);
      DataPool::destroyTCPUser(this_00,this);
    }
  }
  return true;
}

// Address: 0x80b28da
// Name: nsl::TCPUser::getWorkThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:438
// Evidence: ev_c18e25e0d857571f0ae519742bdf4be996b02a70079156d2bc8b40bf55dc0e4c
/* DWARF original prototype: WorkThread * getWorkThread(TCPUser * this) */

WorkThread * __thiscall nsl::TCPUser::getWorkThread(TCPUser *this)

{
  return this->pmWorkThread;
}

// Address: 0x80b28e6
// Name: nsl::TCPUser::onRead
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:496
// Evidence: ev_085ecd75fc5bd51c804266888af271c228295d7037ffe47e373885ebe4bd349d
/* DWARF original prototype: int onRead(TCPUser * this) */

int __thiscall nsl::TCPUser::onRead(TCPUser *this)

{
  uint uVar1;
  bool bVar2;
  TraceLog *pTVar3;
  int size;
  char *buf;
  int local_14;
  
                    /* Unresolved local var: int nRead@[???]
                       Unresolved local var: int availableSize@[???] */
  uVar1 = this->mUserId;
  pTVar3 = G_TraceLog();
  TraceLog::sysLog(pTVar3,8,
                   "S=======================================================================[%d]",
                   uVar1);
  local_14 = 0;
  size = RecvBuffer::AvailableSize(&this->mRecvBuffer);
  if (0 < size) {
    buf = RecvBuffer::GetRear(&this->mRecvBuffer);
    local_14 = TCPSocket::recv(this->pSock_,buf,size);
    if (local_14 < 1) {
      if (local_14 == -1) {
        postDisconnected(this,0);
      }
    }
    else {
      pTVar3 = G_TraceLog();
      TraceLog::sysLog(pTVar3,4,"available size : %d, nRead %d\n",size,local_14);
      RecvBuffer::AdjustRear(&this->mRecvBuffer,local_14);
      bVar2 = RecvBuffer::Parse(&this->mRecvBuffer,this);
      if (!bVar2) {
        postDisconnected(this,1);
      }
    }
  }
  return local_14;
}

// Address: 0x80b2a04
// Name: nsl::TCPUser::onWriteByCMsg
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:756
// Evidence: ev_8a3a31f94ae7132421743a5b6842d3ea741ece02e938279fccbe606ac7833d68
/* DWARF original prototype: int onWriteByCMsg(TCPUser * this, CMsgCell * cell) */

int __thiscall nsl::TCPUser::onWriteByCMsg(TCPUser *this,CMsgCell *cell)

{
  bool bVar1;
  TraceLog *pTVar2;
  SOCKET SVar3;
  int iVar4;
  LPSTR pCVar5;
  ISession *pIVar6;
  int iVar7;
  int local_14;
  
                    /* Unresolved local var: int m_SizeByWouldBlock@[???] */
  if (this->pSock_ == (TCPSocket *)0x0) {
    pTVar2 = G_TraceLog();
    TraceLog::sysLog(pTVar2,7,"onWrite_ : Error(1)");
    return -1;
  }
  SVar3 = TCPSocket::getHandle(this->pSock_);
  if (-1 < SVar3) {
    bVar1 = isAboutToDisconnect(this);
    if ((bVar1) || (bVar1 = isDisconnected(this), bVar1)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (bVar1) {
      pTVar2 = G_TraceLog();
      TraceLog::sysLog(pTVar2,7,"onWrite_ : Error(3)");
      iVar4 = -3;
    }
    else {
      iVar4 = CMsgCell::GetSize(cell);
      if (iVar4 == 0) {
        pTVar2 = G_TraceLog();
        TraceLog::sysLog(pTVar2,7,"onWrite_ : Error(4)");
        iVar4 = -4;
      }
      else {
        local_14 = CMsgCell::GetSize(cell);
        while (iVar4 = this->m_PosByWouldBlock, iVar7 = CMsgCell::GetSize(cell), iVar4 != iVar7) {
                    /* Unresolved local var: int nSent@[???] */
          iVar7 = CMsgCell::GetSize(cell);
          iVar4 = this->m_PosByWouldBlock;
          pCVar5 = CMsgCell::GetBuf(cell);
          iVar4 = TCPSocket::send(this->pSock_,pCVar5 + this->m_PosByWouldBlock,iVar7 - iVar4);
          if (iVar4 < 1) {
            if (iVar4 == 0) {
              iVar7 = CMsgCell::GetSize(cell);
              iVar4 = this->m_PosByWouldBlock;
              pTVar2 = G_TraceLog();
              TraceLog::sysLog(pTVar2,3,&DAT_081612f4,iVar4,local_14,iVar7);
              return 0;
            }
            pTVar2 = G_TraceLog();
            TraceLog::sysLog(pTVar2,3,"Fail OnWriteByCMsg");
            postDisconnected(this,0x1e);
            if (iVar4 == -100) {
              pIVar6 = getSession(this);
              (*pIVar6->_vptr_ISession[1])(pIVar6);
            }
            return -5;
          }
          this->m_PosByWouldBlock = this->m_PosByWouldBlock + iVar4;
          local_14 = local_14 - iVar4;
          iVar7 = CMsgCell::GetSize(cell);
          iVar4 = this->m_PosByWouldBlock;
          pTVar2 = G_TraceLog();
          TraceLog::sysLog(pTVar2,3,&DAT_081612a8,iVar4,local_14,iVar7);
          iVar7 = CMsgCell::GetSize(cell);
          iVar4 = this->m_PosByWouldBlock;
          pTVar2 = G_TraceLog();
          TraceLog::sysLog(pTVar2,3,&DAT_081612cc,iVar4,local_14,iVar7);
        }
        iVar7 = CMsgCell::GetSize(cell);
        iVar4 = this->m_PosByWouldBlock;
        pTVar2 = G_TraceLog();
        TraceLog::sysLog(pTVar2,3,&DAT_0816132c,iVar4,local_14,iVar7);
        this->m_PosByWouldBlock = 0;
        iVar4 = 1;
      }
    }
    return iVar4;
  }
  pTVar2 = G_TraceLog();
  TraceLog::sysLog(pTVar2,7,"onWrite_ : Error(2)");
  return -2;
}

// Address: 0x80b2d20
// Name: nsl::TCPUser::PopSendMessage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:837
// Evidence: ev_6152f15e1c49ec4c15477b44b66d4a57bd40410ad20cc7102ab277dcb2873521
/* DWARF original prototype: Message * PopSendMessage(TCPUser * this) */

Message * __thiscall nsl::TCPUser::PopSendMessage(TCPUser *this)

{
  bool bVar1;
  Message **ppMVar2;
  Message *local_10;
  
                    /* Unresolved local var: Message * pMessage@[???] */
  bVar1 = std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::empty(&this->wouldBlockQueue);
  if (bVar1) {
    ppMVar2 = std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::front
                        (&this->mSendMessageQueue);
    local_10 = *ppMVar2;
    std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::pop_front(&this->mSendMessageQueue);
  }
  else {
    ppMVar2 = std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::front
                        (&this->wouldBlockQueue);
    local_10 = *ppMVar2;
    std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::pop_front(&this->wouldBlockQueue);
  }
  return local_10;
}

// Address: 0x80b2d84
// Name: nsl::TCPUser::ClearRecvMsgs
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:863
// Evidence: ev_be38e62a257c588e6c37587db1a959161bc54688790ee4057092f5df094cab3b
/* DWARF original prototype: void ClearRecvMsgs(TCPUser * this) */

void __thiscall nsl::TCPUser::ClearRecvMsgs(TCPUser *this)

{
  bool bVar1;
  
  do {
    bVar1 = RecvBuffer::ClearUsedMsgs(&this->mRecvBuffer);
  } while (!bVar1);
  return;
}

// Address: 0x80b2da3
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:887
// Evidence: ev_0b89f310012fa7ea039c67ce8e1aff67e81d1b180c570bf9dc0080b4f6f2a95e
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

// Address: 0x80b2e65
// Name: _GLOBAL__I__ZN3nsl7TCPUserC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TCPUser.cpp:887
// Evidence: ev_5ccb7ea01662edfe68145df52edc53ae38dcfb366991f581f5e85fa8f1137212
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl7TCPUserC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

