/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8068b80
// Name: auction::Character::Character
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:18
// Evidence: ev_f7d1f5b887f28aa224ff544183d3075ef5978f9c50ec593db4307b243e34cc40
/* DWARF original prototype: void Character(Character * this) */

void __thiscall auction::Character::Character(Character *this)

{
  Zone *pZVar1;
  
  nsl::ISession::ISession(&this->super_ISession);
  (this->super_ISession)._vptr_ISession = (_func_int_varargs **)&PTR_onClose_08154250;
                    /* try { // try from 08068b9c to 08068ba0 has its CatchHandler @ 08068bb5 */
  pZVar1 = G_Zone();
  this->mZone = pZVar1;
  this->bActiveUser = false;
  return;
}

// Address: 0x8068bd0
// Name: auction::Character::setArea
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:26
// Evidence: ev_c7edd1f6d84e2dd3898dccfaf265e6ffe79d3d0baaeca8cf8970b375af223efd
/* DWARF original prototype: bool setArea(Character * this, int areaIndex) */

bool __thiscall auction::Character::setArea(Character *this,int areaIndex)

{
  uint id;
  bool bVar1;
  Zone *pZVar2;
  
  this->bActiveUser = false;
  this->mAreaIndex = areaIndex;
  id = this->mCharacKey;
  pZVar2 = G_Zone();
  bVar1 = nsl::IArea::regist(pZVar2->mArea[areaIndex],id,&this->super_ISession);
  return bVar1;
}

// Address: 0x8068c14
// Name: auction::Character::setCharacKey
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:35
// Evidence: ev_17361a88ed8162c624a77b62870fe61eaa6e38743f67f5c3498bd712549bbecc
/* DWARF original prototype: void setCharacKey(Character * this, uint characKey) */

void __thiscall auction::Character::setCharacKey(Character *this,uint characKey)

{
  this->mCharacKey = characKey;
  return;
}

// Address: 0x8068c22
// Name: auction::Character::getCharacKey
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:41
// Evidence: ev_f91a95f42b86b82268768fcc193d2d1af320b11bec2a04a2a10b05ea6a5a5008
/* DWARF original prototype: uint getCharacKey(Character * this) */

uint __thiscall auction::Character::getCharacKey(Character *this)

{
  return this->mCharacKey;
}

// Address: 0x8068c2e
// Name: auction::Character::setActiveTCPUser
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:47
// Evidence: ev_144344be932445b82da8c8187900e0b7ea61e7009f628e7487c50442740c58c4
/* DWARF original prototype: void setActiveTCPUser(Character * this, ConInterface * info) */

void __thiscall auction::Character::setActiveTCPUser(Character *this,ConInterface *info)

{
  TCPUser *pUser;
  
                    /* Unresolved local var: TCPUser * u@[???] */
  this->conInfo = info;
  pUser = nsl::ConInterface::getTCPUser(this->conInfo);
  nsl::ISession::setTCPUser(&this->super_ISession,pUser);
  nsl::TCPUser::setSession(pUser,&this->super_ISession);
  this->bActiveUser = true;
  return;
}

// Address: 0x8068c7c
// Name: auction::Character::setPassiveTCPUser
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:61
// Evidence: ev_7b6b4b3081668c670d3a4d2c09f4951d87914412809e5484959f7e157942244a
/* DWARF original prototype: void setPassiveTCPUser(Character * this, TCPUser * u) */

void __thiscall auction::Character::setPassiveTCPUser(Character *this,TCPUser *u)

{
  nsl::TCPUser::setSession(u,&this->super_ISession);
  nsl::ISession::setTCPUser(&this->super_ISession,u);
  this->bActiveUser = false;
  return;
}

// Address: 0x8068cb0
// Name: auction::Character::setInterHandler
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:70
// Evidence: ev_e37e1701adfc051f74767c6cd701d08cd440719ae7af872b702c4b7ef823a23a
/* DWARF original prototype: void setInterHandler(Character * this, InterHandler * pHandler) */

void __thiscall auction::Character::setInterHandler(Character *this,InterHandler *pHandler)

{
  this->TInterHandler = pHandler;
  return;
}

// Address: 0x8068cbe
// Name: auction::Character::onClose
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:79
// Evidence: ev_915ed7bd0b24a52bda14d62bf58ac514b1319f344ba0788f97ef5863cc6f7ec9
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void onClose(Character * this, bool bActiveClosing) */

void __thiscall auction::Character::onClose(Character *this,bool bActiveClosing)

{
  Message *pMessage;
  CommonDataPool *this_00;
  CMsgCell *this_01;
  INTERNALMSG_HEADER *pIVar1;
  WorkThread *this_02;
  int in_GS_OFFSET;
  INTERNALMSG_DESTROY_CHARACTER local_3d;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: INTERNALMSG_DESTROY_CHARACTER interMsg@[???]
                       Unresolved local var: Message * pNextMsg@[???]
                       Unresolved local var: CMsgCell * pNextCell@[???] */
  printf("Close Type : %d\n",(uint)bActiveClosing);
  INTERNALMSG_DESTROY_CHARACTER::INTERNALMSG_DESTROY_CHARACTER(&local_3d);
  if (this->bActiveUser != false) {
    local_3d.super_INTERNALMSG_HEADER.bActiveJob = true;
    local_3d.pConInfo = this->conInfo;
  }
  local_3d.super_INTERNALMSG_HEADER.workIndex = 0;
  local_3d.super_INTERNALMSG_HEADER.characKey = this->mCharacKey;
  local_3d.areaIndex = this->mAreaIndex;
  local_3d.bActiveClosing = bActiveClosing;
  this_00 = nsl::DataPools::getCommonDataPool
                      (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_14 = nsl::CommonDataPool::createMessage(this_00,1);
  local_10 = nsl::Message::getCellFromMessage(local_14);
  nsl::CMsgCell::operator<<(local_10,&local_3d.super_INTERNALMSG_HEADER);
  pMessage = local_14;
  this_01 = nsl::Message::getCellFromMessage(local_14);
  pIVar1 = nsl::CMsgCell::GetInternalMsg(this_01);
  this_02 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,pIVar1->workIndex);
  nsl::WorkThread::PushTransaction(this_02,&pMessage->super_IMessageStruct);
  return;
}

// Address: 0x8068db2
// Name: auction::Character::onDoClose
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:107
// Evidence: ev_38f2df8b8628b1062a822302213f3c47195f6b1be6d6f892fcc35f66bbfb53ea
/* DWARF original prototype: void onDoClose(Character * this) */

void __thiscall auction::Character::onDoClose(Character *this)

{
  TCPUser *this_00;
  ActiveNetClose *this_01;
  
                    /* Unresolved local var: TCPUser * u@[???] */
  this_00 = nsl::ISession::getTCPUser(&this->super_ISession);
  nsl::TCPUser::setActiveSyncByWorker(this_00,true);
  this_01 = nsl::G_ActiveNetClose();
  nsl::ActiveNetClose::pushActiveClose(this_01,this_00);
  return;
}

// Address: 0x8068df0
// Name: auction::Character::setState
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:116
// Evidence: ev_bd5a0404ee83a49308d66a76c4994dd3817d1bef5a7833c4ab10f8149cb0dc8f
/* DWARF original prototype: void setState(Character * this, STATE_COMMON in) */

void __thiscall auction::Character::setState(Character *this,STATE_COMMON in)

{
  IState *pIVar1;
  
  if (this->currentState != (IState *)0x0) {
    (*this->currentState->_vptr_IState[1])(this->currentState);
    operator_delete(this->currentState);
  }
  if (in == STATE_MOVE) {
    pIVar1 = operator_new(8);
    Stand::Stand((Stand *)pIVar1);
    this->currentState = pIVar1;
  }
  else if (in == STATE_CAST) {
    pIVar1 = operator_new(8);
    Cast::Cast((Cast *)pIVar1);
    this->currentState = pIVar1;
  }
  else if (in == STATE_ATTACK) {
    pIVar1 = operator_new(8);
    Attack::Attack((Attack *)pIVar1);
    this->currentState = pIVar1;
  }
  else {
    pIVar1 = operator_new(8);
    Move::Move((Move *)pIVar1);
    this->currentState = pIVar1;
  }
  (**this->currentState->_vptr_IState)(this->currentState);
  return;
}

// Address: 0x8068ee4
// Name: auction::Character::onMove
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:147
// Evidence: ev_da746e8d9b56fb4ac60ab0bc805a7b38049febd183ecbc338b3afbf3cfb6580e
/* DWARF original prototype: void onMove(Character * this) */

void __thiscall auction::Character::onMove(Character *this)

{
  setState(this,STATE_MOVE);
  return;
}

// Address: 0x8068f00
// Name: auction::Character::onStand
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:153
// Evidence: ev_22c946c8c6ea6aa152f5de96f6ebb64542bceaaf97699bc2e4cf129b7662170a
/* DWARF original prototype: void onStand(Character * this) */

void __thiscall auction::Character::onStand(Character *this)

{
  setState(this,STATE_STAND);
  return;
}

// Address: 0x8068f1c
// Name: auction::Character::onAttack
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:159
// Evidence: ev_8e73e3b9968be5209d9c7703e2fc82231e6d5d84aeb55afeebb777d228d15f15
/* DWARF original prototype: void onAttack(Character * this) */

void __thiscall auction::Character::onAttack(Character *this)

{
  setState(this,STATE_ATTACK);
  return;
}

// Address: 0x8068f38
// Name: auction::Character::onCast
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:165
// Evidence: ev_9f57f0df88e4245640f337877782c7a5fef21ea5ff591b8f244b544ee3d57271
/* DWARF original prototype: void onCast(Character * this) */

void __thiscall auction::Character::onCast(Character *this)

{
  setState(this,STATE_CAST);
  return;
}

// Address: 0x8068f53
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:170
// Evidence: ev_b37b1d358e3c1bdc0a5dc2e499ba5bf44192ba9ffea46da7e5f04486a7f37aa4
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
    if (nsl::GlobalInstance<nsl::ActiveNetClose>::sync == '\0') {
      nsl::GlobalInstance<nsl::ActiveNetClose>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::ActiveNetClose>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::ActiveNetClose>::sync,&__dso_handle);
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

// Address: 0x806908f
// Name: _GLOBAL__I__ZN7auction9CharacterC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Character.cpp:170
// Evidence: ev_e801b7fbfed007681435cb3bb90f7df86b0d9184c036f42e21b36f2e6b5124be
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN7auction9CharacterC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

