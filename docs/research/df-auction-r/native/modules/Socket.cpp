/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80ac248
// Name: nsl::UDPSocket::UDPSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:16
// Evidence: ev_533d98f0c8edd755594e2d4173ec9e0db0bb3b4a76e77676fbf611c576f69a4c
/* DWARF original prototype: void UDPSocket(UDPSocket * this) */

void __thiscall nsl::UDPSocket::UDPSocket(UDPSocket *this)

{
  this->sock_ = -1;
  this->port_ = 0;
  return;
}

// Address: 0x80ac260
// Name: nsl::UDPSocket::~UDPSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:22
// Evidence: ev_d695dbb4e4e3369b84b233040e35f8fc8a52fb2de463bb68d60ea94d28fdf4a7
/* DWARF original prototype: void ~UDPSocket(UDPSocket * this, int __in_chrg) */

void __thiscall nsl::UDPSocket::~UDPSocket(UDPSocket *this,int __in_chrg)

{
  close(this);
  return;
}

// Address: 0x80ac274
// Name: nsl::UDPSocket::open
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:28
// Evidence: ev_d4ae6390836127d4bd9a4e0ffcb0bfd6478e2ab4f7ca68c25713f639f7d50acc
/* DWARF original prototype: bool open(UDPSocket * this) */

bool __thiscall nsl::UDPSocket::open(UDPSocket *this)

{
  bool bVar1;
  int iVar2;
  int *piVar3;
  
  if (this->sock_ == -1) {
    iVar2 = socket(2,2,0);
    this->sock_ = iVar2;
    if (this->sock_ == -1) {
                    /* Unresolved local var: int err@[???] */
      piVar3 = __errno_location();
      printf("Could not create a UDP socket : %d\n",*piVar3);
      bVar1 = false;
    }
    else {
      bVar1 = true;
    }
  }
  else {
    bVar1 = false;
  }
  return bVar1;
}

// Address: 0x80ac2e2
// Name: nsl::UDPSocket::bind
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:47
// Evidence: ev_7cf0afab083810df2b29a139f4b525fc7392fc57918f85e901a6190485bcefc8
/* DWARF original prototype: bool bind(UDPSocket * this, char * strIp, ushort port) */

bool __thiscall nsl::UDPSocket::bind(UDPSocket *this,char *strIp,ushort port)

{
  uint16_t uVar1;
  in_addr_t iVar2;
  int iVar3;
  
  this->port_ = port;
  memset(&this->adrs_,0,0x10);
  (this->adrs_).sin_family = 2;
  iVar2 = inet_addr(strIp);
  (this->adrs_).sin_addr.s_addr = iVar2;
  uVar1 = htons(this->port_);
  (this->adrs_).sin_port = uVar1;
  iVar3 = ::bind(this->sock_,(sockaddr *)&this->adrs_,0x10);
  if (iVar3 != 0) {
    printf("Udp Port binding fail, %s , %d\n",strIp,(uint)port);
  }
  return iVar3 == 0;
}

// Address: 0x80ac39e
// Name: nsl::UDPSocket::bind
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:66
// Evidence: ev_50b09ad97eb7e65d2210dd947a04e497055b0abb56fadd6a64834fe56a75caa1
/* DWARF original prototype: bool bind(UDPSocket * this, ushort port, bool bNonBlock) */

bool __thiscall nsl::UDPSocket::bind(UDPSocket *this,ushort port,bool bNonBlock)

{
  bool bVar1;
  uint16_t uVar2;
  uint32_t uVar3;
  int iVar4;
  int *piVar5;
  char *pcVar6;
  
  this->port_ = port;
  memset(&this->adrs_,0,0x10);
  (this->adrs_).sin_family = 2;
  uVar3 = htonl(0);
  (this->adrs_).sin_addr.s_addr = uVar3;
  uVar2 = htons(this->port_);
  (this->adrs_).sin_port = uVar2;
  iVar4 = ::bind(this->sock_,(sockaddr *)&this->adrs_,0x10);
  if (iVar4 == 0) {
    if (bNonBlock) {
      setOptNonBlock(this);
    }
    bVar1 = true;
  }
  else {
                    /* Unresolved local var: int err@[???] */
    piVar5 = __errno_location();
    iVar4 = *piVar5;
    if (iVar4 == 0x62) {
      printf("Port %d for receiving UDP is in use\n",(uint)port);
    }
    else if (iVar4 == 99) {
      puts("Cannot assign requested address");
    }
    else if (iVar4 != 0) {
      pcVar6 = strerror(iVar4);
      printf("Could not bind UDP receive port. Error= %d , strerror = %s\n",iVar4,pcVar6);
    }
    bVar1 = false;
  }
  return bVar1;
}

// Address: 0x80ac4be
// Name: nsl::UDPSocket::setOptNonBlock
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:118
// Evidence: ev_eb4819979550b305fea890e6e3537f4603a96728b63d809c87fbeb4cbc7a38e0
/* DWARF original prototype: bool setOptNonBlock(UDPSocket * this) */

bool __thiscall nsl::UDPSocket::setOptNonBlock(UDPSocket *this)

{
  uint uVar1;
  int iVar2;
  
                    /* Unresolved local var: int flags@[???] */
  uVar1 = fcntl(this->sock_,3,0);
  iVar2 = fcntl(this->sock_,4,uVar1 | 0x800);
  return -1 < iVar2;
}

// Address: 0x80ac51c
// Name: nsl::UDPSocket::send
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:137
// Evidence: ev_03011f276f84ec5ce3425d6f59706769c7e0ed52270a5a301622d15697e5b8f7
/* DWARF original prototype: int send(UDPSocket * this, char * buf, int size, ushort nPort, char *
   szDestIp) */

int __thiscall nsl::UDPSocket::send(UDPSocket *this,char *buf,int size,ushort nPort,char *szDestIp)

{
  int *piVar1;
  sockaddr local_20;
  ssize_t local_10;
  
                    /* Unresolved local var: sockaddr_in to@[???]
                       Unresolved local var: int n_bytes@[???] */
  if ((buf == (char *)0x0) || (size < 1)) {
    local_10 = -1;
  }
  else if (szDestIp == (char *)0x0) {
    local_10 = 0;
  }
  else {
    memset(&local_20,0,0x10);
    local_20.sa_family = 2;
    local_20.sa_data._0_2_ = htons(nPort);
    local_20.sa_data._2_4_ = inet_addr(szDestIp);
    local_10 = sendto(this->sock_,buf,size,0,&local_20,0x10);
    if ((local_10 < 0) &&
       (((piVar1 = __errno_location(), *piVar1 == 0xb ||
         (piVar1 = __errno_location(), *piVar1 == 0xb)) ||
        (piVar1 = __errno_location(), *piVar1 == 4)))) {
      local_10 = 0;
    }
  }
  return local_10;
}

// Address: 0x80ac5fa
// Name: nsl::UDPSocket::recv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:167
// Evidence: ev_ff9624d5d8c3ce806cc10f4f000af235557c5e4f50ac742471986b8153334d3e
/* DWARF original prototype: int recv(UDPSocket * this, char * buf, int size) */

int __thiscall nsl::UDPSocket::recv(UDPSocket *this,char *buf,int size)

{
  int *piVar1;
  socklen_t local_14;
  ssize_t local_10;
  
                    /* Unresolved local var: int fromLen@[???]
                       Unresolved local var: int len@[???] */
  if ((buf == (char *)0x0) || (size < 1)) {
    local_10 = -1;
  }
  else {
    local_14 = 0x10;
    local_10 = recvfrom(this->sock_,buf,size,0,(sockaddr *)&this->from_,&local_14);
    if (local_10 < 0) {
      piVar1 = __errno_location();
      if (((*piVar1 == 0xb) || (piVar1 = __errno_location(), *piVar1 == 4)) ||
         (piVar1 = __errno_location(), *piVar1 == 0xb)) {
        local_10 = 0;
      }
      else {
        local_10 = -1;
      }
    }
  }
  return local_10;
}

// Address: 0x80ac696
// Name: nsl::UDPSocket::getHandle
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:191
// Evidence: ev_2d886a9a147c77472b02672de13ee61fd98b1ba54f8e650b52d8537b29536ac3
/* DWARF original prototype: SOCKET getHandle(UDPSocket * this) */

SOCKET __thiscall nsl::UDPSocket::getHandle(UDPSocket *this)

{
  return this->sock_;
}

// Address: 0x80ac6a0
// Name: nsl::UDPSocket::close
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:196
// Evidence: ev_daedf706a05b5ad199b48914ef0c5ce392cb15dc2763ea4b438a1ff31e38bfb6
/* DWARF original prototype: void close(UDPSocket * this) */

void __thiscall nsl::UDPSocket::close(UDPSocket *this)

{
  if (this->sock_ != -1) {
    ::close(this->sock_);
    this->sock_ = -1;
    this->port_ = 0;
  }
  return;
}

// Address: 0x80ac6d4
// Name: nsl::UDPSocket::setOptResizeSendBuf
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:213
// Evidence: ev_49b2d8db825347c24846130e980eed459e9d672a5a4fca4a1bfdabdbd1d4c462
/* DWARF original prototype: bool setOptResizeSendBuf(UDPSocket * this, int size) */

bool __thiscall nsl::UDPSocket::setOptResizeSendBuf(UDPSocket *this,int size)

{
  bool bVar1;
  int iVar2;
  
                    /* Unresolved local var: int ret@[???] */
  if (size < 1) {
    bVar1 = false;
  }
  else {
    iVar2 = setsockopt(this->sock_,1,7,&size,4);
    if (iVar2 < 0) {
      bVar1 = false;
    }
    else {
      bVar1 = true;
    }
  }
  return bVar1;
}

// Address: 0x80ac72c
// Name: nsl::UDPSocket::setOptResizeRecvBuf
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:233
// Evidence: ev_cccc9ade688e6d00546e5774cbaad562f2ce0e7930a7a16c0fe82b47890595ec
/* DWARF original prototype: bool setOptResizeRecvBuf(UDPSocket * this, int size) */

bool __thiscall nsl::UDPSocket::setOptResizeRecvBuf(UDPSocket *this,int size)

{
  bool bVar1;
  int iVar2;
  
                    /* Unresolved local var: int ret@[???] */
  if (size < 1) {
    bVar1 = false;
  }
  else {
    iVar2 = setsockopt(this->sock_,1,8,&size,4);
    if (iVar2 < 0) {
      bVar1 = false;
    }
    else {
      bVar1 = true;
    }
  }
  return bVar1;
}

// Address: 0x80ac784
// Name: nsl::UDPSocket::pollReadEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:254
// Evidence: ev_d78f5bf92c6bf89491369c2e35bf89966e7c91c55986762ec2347b5c79fa62c3
/* DWARF original prototype: bool pollReadEvent(UDPSocket * this) */

bool __thiscall nsl::UDPSocket::pollReadEvent(UDPSocket *this)

{
  int iVar1;
  fd_set local_b0;
  timeval local_30;
  uint local_24;
  fd_set *local_20;
  
                    /* Unresolved local var: FD_SET set@[???]
                       Unresolved local var: timeval waitTimeStr@[???]
                       Unresolved local var: int result@[???]
                       Unresolved local var: uint __i@[???]
                       Unresolved local var: fd_set * __arr@[???] */
  local_20 = &local_b0;
  for (local_24 = 0; local_24 < 0x20; local_24 = local_24 + 1) {
    local_b0.fds_bits[local_24] = 0;
  }
  local_b0.fds_bits[(uint)this->sock_ >> 5] =
       1 << ((byte)this->sock_ & 0x1f) | local_b0.fds_bits[(uint)this->sock_ >> 5];
  local_30.tv_sec = 0;
  local_30.tv_usec = 5000;
  iVar1 = select(2,&local_b0,(fd_set *)0x0,(fd_set *)0x0,&local_30);
  return iVar1 != 0;
}

// Address: 0x80ac850
// Name: nsl::UDPSocket::pollWriteEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:274
// Evidence: ev_d0b118d7218a7f6240f6fe21a5f52320186a06b26fe97e100dd57ea0d7ca7c6d
/* DWARF original prototype: bool pollWriteEvent(UDPSocket * this) */

bool __thiscall nsl::UDPSocket::pollWriteEvent(UDPSocket *this)

{
  int iVar1;
  fd_set local_b0;
  timeval local_30;
  uint local_24;
  fd_set *local_20;
  
                    /* Unresolved local var: FD_SET set@[???]
                       Unresolved local var: timeval waitTimeStr@[???]
                       Unresolved local var: int result@[???]
                       Unresolved local var: uint __i@[???]
                       Unresolved local var: fd_set * __arr@[???] */
  local_20 = &local_b0;
  for (local_24 = 0; local_24 < 0x20; local_24 = local_24 + 1) {
    local_b0.fds_bits[local_24] = 0;
  }
  local_b0.fds_bits[(uint)this->sock_ >> 5] =
       1 << ((byte)this->sock_ & 0x1f) | local_b0.fds_bits[(uint)this->sock_ >> 5];
  local_30.tv_sec = 0;
  local_30.tv_usec = 0;
  iVar1 = select(2,(fd_set *)0x0,&local_b0,(fd_set *)0x0,&local_30);
  return iVar1 != 0;
}

// Address: 0x80ac91c
// Name: nsl::UDPSocket::pollErrorEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:294
// Evidence: ev_1043ba90af4fc0a23b13641f57afb64a95fc5876a9e3fbf5275cca5e1110200b
/* DWARF original prototype: bool pollErrorEvent(UDPSocket * this) */

bool __thiscall nsl::UDPSocket::pollErrorEvent(UDPSocket *this)

{
  int iVar1;
  fd_set local_b0;
  timeval local_30;
  uint local_24;
  fd_set *local_20;
  
                    /* Unresolved local var: FD_SET set@[???]
                       Unresolved local var: timeval waitTimeStr@[???]
                       Unresolved local var: int result@[???]
                       Unresolved local var: uint __i@[???]
                       Unresolved local var: fd_set * __arr@[???] */
  local_20 = &local_b0;
  for (local_24 = 0; local_24 < 0x20; local_24 = local_24 + 1) {
    local_b0.fds_bits[local_24] = 0;
  }
  local_b0.fds_bits[(uint)this->sock_ >> 5] =
       1 << ((byte)this->sock_ & 0x1f) | local_b0.fds_bits[(uint)this->sock_ >> 5];
  local_30.tv_sec = 0;
  local_30.tv_usec = 0;
  iVar1 = select(2,(fd_set *)0x0,(fd_set *)0x0,&local_b0,&local_30);
  return iVar1 != 0;
}

// Address: 0x80ac9e8
// Name: nsl::TCPSocket::TCPSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:314
// Evidence: ev_89012156ca169b5b43f387889ca646b0a8e21d4994243016648fa5142e1649d8
/* DWARF original prototype: void TCPSocket(TCPSocket * this) */

void __thiscall nsl::TCPSocket::TCPSocket(TCPSocket *this)

{
  this->sock_ = -1;
  this->mSendRetryCount = 0;
  memset(this->c_adrs_,0,4);
  this->port_ = 0;
  return;
}

// Address: 0x80aca2a
// Name: nsl::TCPSocket::~TCPSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:323
// Evidence: ev_c2efe97c4ee66c127eced3667b09677a4d39a2ac521767c8edd6f492f65ef357
/* DWARF original prototype: void ~TCPSocket(TCPSocket * this, int __in_chrg) */

void __thiscall nsl::TCPSocket::~TCPSocket(TCPSocket *this,int __in_chrg)

{
  close(this);
  return;
}

// Address: 0x80aca3e
// Name: nsl::TCPSocket::open
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:329
// Evidence: ev_8684a477448d12e828858b4ed1770d165ab1a1da60643e221a6c65dc575224bd
/* DWARF original prototype: bool open(TCPSocket * this) */

bool __thiscall nsl::TCPSocket::open(TCPSocket *this)

{
  int iVar1;
  int *piVar2;
  Script *pSVar3;
  bool bVar4;
  
  iVar1 = socket(2,1,6);
  this->sock_ = iVar1;
  bVar4 = this->sock_ != -1;
  if (bVar4) {
    pSVar3 = G_Script();
    iVar1 = Script::findIntValue(pSVar3,0,0xb);
    setOptResizeSendBuf(this,iVar1);
    pSVar3 = G_Script();
    iVar1 = Script::findIntValue(pSVar3,0,10);
    setOptResizeRecvBuf(this,iVar1);
    setOptLinger(this,false);
    setOptNagle(this,false);
  }
  else {
                    /* Unresolved local var: int err@[???] */
    piVar2 = __errno_location();
    printf("Could not create a TDP socket : %d\n",*piVar2);
  }
  return bVar4;
}

// Address: 0x80acb1c
// Name: nsl::TCPSocket::bind
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:353
// Evidence: ev_396ec621eca28bfff0ec6e0a24e644dcaa23427e03d8e7c60783f36c48f31a8a
/* DWARF original prototype: bool bind(TCPSocket * this, ushort port, bool bNonBlock) */

bool __thiscall nsl::TCPSocket::bind(TCPSocket *this,ushort port,bool bNonBlock)

{
  bool bVar1;
  int iVar2;
  sockaddr local_1c;
  
                    /* Unresolved local var: sockaddr_in svradr@[???] */
  setOptReuseAdrs(this,true);
  memset(&local_1c,0,0x10);
  local_1c.sa_family = 2;
  local_1c.sa_data._0_2_ = htons(port);
  local_1c.sa_data[2] = '\0';
  local_1c.sa_data[3] = '\0';
  local_1c.sa_data[4] = '\0';
  local_1c.sa_data[5] = '\0';
  iVar2 = ::bind(this->sock_,&local_1c,0x10);
  if (iVar2 < 0) {
    close(this);
    bVar1 = false;
  }
  else {
    if (bNonBlock) {
      setOptNonBlock(this);
    }
    printf("succeeded in binding TCP socket port #%d\n",(uint)port);
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x80acbdc
// Name: nsl::TCPSocket::listen
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:383
// Evidence: ev_1665944c68f5ac0bff6428b2f5696e6df45c3b4ee8c2e560aa1b08199df5dd95
/* DWARF original prototype: bool listen(TCPSocket * this, int back_log) */

bool __thiscall nsl::TCPSocket::listen(TCPSocket *this,int back_log)

{
  int iVar1;
  
  iVar1 = ::listen(this->sock_,back_log);
  if (-1 >= iVar1) {
    close(this);
  }
  return -1 < iVar1;
}

// Address: 0x80acc16
// Name: nsl::TCPSocket::send
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:397
// Evidence: ev_0d4bb769f6e6d2924374089b8d2c8f97cb4ee3a84312b82ed30364b0c4d265ed
/* DWARF original prototype: int send(TCPSocket * this, char * buf, int size) */

int __thiscall nsl::TCPSocket::send(TCPSocket *this,char *buf,int size)

{
  byte bVar1;
  byte bVar2;
  byte bVar3;
  byte bVar4;
  ushort uVar5;
  int __errnum;
  TraceLog *pTVar6;
  int iVar7;
  int *piVar8;
  char *pcVar9;
  
                    /* Unresolved local var: int n_bytes@[???]
                       Unresolved local var: int error_number@[???] */
  if ((buf == (char *)0x0) || (size < 1)) {
    pTVar6 = G_TraceLog();
    TraceLog::sysLog(pTVar6,0,"buf error or size-%d error",size);
    iVar7 = -1;
  }
  else {
    iVar7 = write(this->sock_,buf,size);
    piVar8 = __errno_location();
    __errnum = *piVar8;
    if (iVar7 < 1) {
      if (((__errnum == 0xb) || (__errnum == 4)) || (__errnum == 0xb)) {
        if (__errnum == 0xb) {
          pTVar6 = G_TraceLog();
          TraceLog::sysLog(pTVar6,0,"EAGAIN");
        }
        else if (__errnum == 4) {
          pTVar6 = G_TraceLog();
          TraceLog::sysLog(pTVar6,0,"EINTR");
        }
        else if (__errnum == 0xb) {
          pTVar6 = G_TraceLog();
          TraceLog::sysLog(pTVar6,0,"EWOULDBLOCK");
        }
        this->mSendRetryCount = this->mSendRetryCount + 1;
        if (this->mSendRetryCount < 0x65) {
          pcVar9 = strerror(__errnum);
          pTVar6 = G_TraceLog();
          TraceLog::sysLog(pTVar6,0,"tcp send retry=\'%d\', error =\'%s(%d)\'",iVar7,pcVar9,__errnum
                          );
          iVar7 = 0;
        }
        else {
          uVar5 = this->port_;
          bVar1 = this->c_adrs_[3];
          bVar2 = this->c_adrs_[2];
          bVar3 = this->c_adrs_[1];
          bVar4 = this->c_adrs_[0];
          pTVar6 = G_TraceLog();
          TraceLog::sysLog(pTVar6,7,"So many retry. so disconnect him, %d.%d.%d.%d:%d",(uint)bVar4,
                           (uint)bVar3,(uint)bVar2,(uint)bVar1,(uint)uVar5);
          this->mSendRetryCount = 0;
          iVar7 = -100;
        }
      }
      else if (__errnum == 0) {
        pTVar6 = G_TraceLog();
        TraceLog::sysLog(pTVar6,0,"if errno == 0 then Critcal Problem!! YOU MUST CHECK THIS!!!");
        iVar7 = 0;
      }
      else {
        piVar8 = __errno_location();
        pcVar9 = strerror(*piVar8);
        pTVar6 = G_TraceLog();
        TraceLog::sysLog(pTVar6,0,"tcp send fail=\'%d\', error =\'%s\'",iVar7,pcVar9);
        this->mSendRetryCount = 0;
        iVar7 = -1;
      }
    }
    else {
      this->mSendRetryCount = 0;
    }
  }
  return iVar7;
}

// Address: 0x80ace84
// Name: nsl::TCPSocket::recv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:486
// Evidence: ev_a07870b00fdc0ceba3105d9433de9ca25fcf1bb7dc3d3d62d1a78c1fba6e639b
/* DWARF original prototype: int recv(TCPSocket * this, char * buf, int size) */

int __thiscall nsl::TCPSocket::recv(TCPSocket *this,char *buf,int size)

{
  TraceLog *pTVar1;
  ssize_t sVar2;
  int *piVar3;
  char *pcVar4;
  
                    /* Unresolved local var: int nRead@[???] */
  if ((buf == (char *)0x0) || (size < 1)) {
    pTVar1 = G_TraceLog();
    TraceLog::sysLog(pTVar1,7,"In recv : recv buffer is null");
    return -1;
  }
  sVar2 = read(this->sock_,buf,size);
  if (sVar2 < 0) {
    piVar3 = __errno_location();
    if ((((*piVar3 == 0xb) || (piVar3 = __errno_location(), *piVar3 == 4)) ||
        (piVar3 = __errno_location(), *piVar3 == 0xb)) ||
       (piVar3 = __errno_location(), *piVar3 == 0)) {
      return 0;
    }
  }
  else if (sVar2 == 0) {
    piVar3 = __errno_location();
    pcVar4 = strerror(*piVar3);
    pTVar1 = G_TraceLog();
    TraceLog::sysLog(pTVar1,8,"tcp recv : FIN recv, %s",pcVar4);
    return -1;
  }
  pTVar1 = G_TraceLog();
  TraceLog::sysLog(pTVar1,8,"tcp recv =\'%d\'",sVar2);
  return sVar2;
}

// Address: 0x80acf84
// Name: nsl::TCPSocket::getHandle
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:537
// Evidence: ev_9ffa7e177b27d4b009dcc82bbba6d23a8ca79b7d9284e7db42e27c2f833d69a2
/* DWARF original prototype: SOCKET getHandle(TCPSocket * this) */

SOCKET __thiscall nsl::TCPSocket::getHandle(TCPSocket *this)

{
  return this->sock_;
}

// Address: 0x80acf8e
// Name: nsl::TCPSocket::shutdown
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:542
// Evidence: ev_76e4e30f8d541f9c9eed7d73072fc38cc77d166ba3c7f4005a60012d0c8d57a5
/* DWARF original prototype: void shutdown(TCPSocket * this, int opt) */

void __thiscall nsl::TCPSocket::shutdown(TCPSocket *this,int opt)

{
  return;
}

// Address: 0x80acf9c
// Name: nsl::TCPSocket::close
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:554
// Evidence: ev_569c9f529dc2cfb15a4ce932469f4b2b65d21f7dc78676635e0eaaf0a8724fae
/* DWARF original prototype: void close(TCPSocket * this) */

void __thiscall nsl::TCPSocket::close(TCPSocket *this)

{
  if (this->sock_ != -1) {
    ::close(this->sock_);
    this->sock_ = -1;
    memset(this->c_adrs_,0,4);
    this->port_ = 0;
  }
  return;
}

// Address: 0x80acfee
// Name: nsl::TCPSocket::setOptNonBlock
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:572
// Evidence: ev_8965d3eb2d0d778844ba4d26711f96953297b20b756c3848e56dfeda49e4250d
/* DWARF original prototype: bool setOptNonBlock(TCPSocket * this) */

bool __thiscall nsl::TCPSocket::setOptNonBlock(TCPSocket *this)

{
  uint uVar1;
  int iVar2;
  
                    /* Unresolved local var: int flags@[???] */
  uVar1 = fcntl(this->sock_,3,0);
  iVar2 = fcntl(this->sock_,4,uVar1 | 0x800);
  return -1 < iVar2;
}

// Address: 0x80ad04c
// Name: nsl::TCPSocket::setOptReuseAdrs
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:596
// Evidence: ev_be2c849044a1441c5346c9fa932633739aade13fda4e9777957567148d98000d
/* DWARF original prototype: bool setOptReuseAdrs(TCPSocket * this, bool b) */

bool __thiscall nsl::TCPSocket::setOptReuseAdrs(TCPSocket *this,bool b)

{
  int iVar1;
  uint local_10 [3];
  
                    /* Unresolved local var: int t@[???] */
  local_10[0] = (uint)b;
  iVar1 = setsockopt(this->sock_,1,2,local_10,4);
  return -1 < iVar1;
}

// Address: 0x80ad0b6
// Name: nsl::TCPSocket::setOptLinger
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:610
// Evidence: ev_a914d7a1a42c9874eb918144b1e69e72726c0b1b398e0050ba07cde8ca47afb5
/* DWARF original prototype: bool setOptLinger(TCPSocket * this, bool b) */

bool __thiscall nsl::TCPSocket::setOptLinger(TCPSocket *this,bool b)

{
  int iVar1;
  uint local_14 [4];
  
                    /* Unresolved local var: linger l@[???] */
  local_14[0] = (uint)b;
  local_14[1] = 0;
  iVar1 = setsockopt(this->sock_,1,0xd,local_14,8);
  return -1 < iVar1;
}

// Address: 0x80ad120
// Name: nsl::TCPSocket::setOptNagle
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:624
// Evidence: ev_1fa354c2c2637bb67ce1a0c96bd86780b81326d45de9d678634f251ba566f9a5
/* DWARF original prototype: bool setOptNagle(TCPSocket * this, bool b) */

bool __thiscall nsl::TCPSocket::setOptNagle(TCPSocket *this,bool b)

{
  int iVar1;
  uint local_14 [4];
  
                    /* Unresolved local var: int opt_val@[???]
                       Unresolved local var: int state@[???] */
  local_14[0] = (uint)b;
  iVar1 = setsockopt(this->sock_,6,1,local_14,4);
  return iVar1 == 0;
}

// Address: 0x80ad17a
// Name: nsl::TCPSocket::connect
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:632
// Evidence: ev_bb69265f5a2a67f35858def671fbc0c47275ad56b27f0f7729c395b02861a845
/* DWARF original prototype: bool connect(TCPSocket * this, char * ip, ushort port) */

bool __thiscall nsl::TCPSocket::connect(TCPSocket *this,char *ip,ushort port)

{
  int iVar1;
  int *piVar2;
  char *pcVar3;
  TraceLog *this_00;
  sockaddr local_20;
  undefined4 local_10;
  
                    /* Unresolved local var: sockaddr_in svradr@[???]
                       Unresolved local var: int len@[???] */
  memset(&local_20,0,0x10);
  local_20.sa_family = 2;
  local_20.sa_data._2_4_ = inet_addr(ip);
  local_20.sa_data._0_2_ = htons(port);
  local_10 = 0x10;
  iVar1 = ::connect(this->sock_,&local_20,0x10);
  if (-1 < iVar1) {
    memcpy(this->c_adrs_,local_20.sa_data + 2,4);
    this->port_ = local_20.sa_data._0_2_;
  }
  else {
    piVar2 = __errno_location();
    pcVar3 = strerror(*piVar2);
    this_00 = G_TraceLog();
    TraceLog::sysLog(this_00,7,"CONNECTION FAIL IP=%s, PORT=%d, reason=%s",ip,(uint)port,pcVar3);
  }
  return -1 < iVar1;
}

// Address: 0x80ad270
// Name: nsl::TCPSocket::connect_nonb
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:657
// Evidence: ev_db932be94a8125071f177b93c8de28367f566711d0d43b92912ffe94677e2711
/* DWARF original prototype: bool connect_nonb(TCPSocket * this, char * ip, ushort port, timeval
   tval) */

bool __thiscall nsl::TCPSocket::connect_nonb(TCPSocket *this,char *ip,ushort port,timeval tval)

{
  bool bVar1;
  int *piVar2;
  uint uVar3;
  int iVar4;
  fd_set local_c8;
  int local_48 [2];
  sockaddr local_40;
  socklen_t local_30;
  int local_2c;
  undefined4 local_28;
  uint local_24;
  fd_set *local_20;
  
                    /* Unresolved local var: sockaddr_in svradr@[???]
                       Unresolved local var: int len@[???]
                       Unresolved local var: int n@[???]
                       Unresolved local var: int error@[???]
                       Unresolved local var: FD_SET wset@[???] */
  memset(&local_40,0,0x10);
  local_40.sa_family = 2;
  local_40.sa_data._2_4_ = inet_addr(ip);
  local_40.sa_data._0_2_ = htons(port);
  local_30 = 0x10;
  setOptNonBlock(this);
  local_28 = 0;
  local_2c = ::connect(this->sock_,&local_40,local_30);
  if ((((local_2c < 0) && (piVar2 = __errno_location(), *piVar2 != 0x73)) &&
      (piVar2 = __errno_location(), *piVar2 != 4)) &&
     ((piVar2 = __errno_location(), *piVar2 != 0xb && (piVar2 = __errno_location(), *piVar2 != 0xb))
     )) {
    return false;
  }
  if (local_2c != 0) {
                    /* Unresolved local var: uint __i@[???]
                       Unresolved local var: fd_set * __arr@[???] */
    local_20 = &local_c8;
    for (local_24 = 0; local_24 < 0x20; local_24 = local_24 + 1) {
      local_c8.fds_bits[local_24] = 0;
    }
    uVar3 = (uint)this->sock_ >> 5;
    local_c8.fds_bits[uVar3] = 1 << ((byte)this->sock_ & 0x1f) | local_c8.fds_bits[uVar3];
    local_2c = select(this->sock_ + 1,(fd_set *)0x0,&local_c8,(fd_set *)0x0,(timeval *)&tval);
    if ((local_2c < 0) && (piVar2 = __errno_location(), *piVar2 != 4)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (bVar1) {
      return false;
    }
    if (local_2c < 1) {
      return false;
    }
                    /* Unresolved local var: socklen_t lon@[???]
                       Unresolved local var: int valopt@[???] */
    local_48[1] = 4;
    iVar4 = getsockopt(this->sock_,1,4,local_48,(socklen_t *)(local_48 + 1));
    if (iVar4 < 0) {
      return false;
    }
    if (local_48[0] != 0) {
      return false;
    }
  }
  memcpy(this->c_adrs_,local_40.sa_data + 2,4);
  this->port_ = local_40.sa_data._0_2_;
  return true;
}

// Address: 0x80ad4a0
// Name: nsl::TCPSocket::pollReadEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:734
// Evidence: ev_adf51a5bf3d577c5f7d9d12b290b4cfa946fe17bf863c02cf6f4c6f3d3fd4b68
/* DWARF original prototype: bool pollReadEvent(TCPSocket * this) */

bool __thiscall nsl::TCPSocket::pollReadEvent(TCPSocket *this)

{
  int iVar1;
  fd_set local_b0;
  timeval local_30;
  uint local_24;
  fd_set *local_20;
  
                    /* Unresolved local var: FD_SET set@[???]
                       Unresolved local var: timeval waitTimeStr@[???]
                       Unresolved local var: int result@[???]
                       Unresolved local var: uint __i@[???]
                       Unresolved local var: fd_set * __arr@[???] */
  local_20 = &local_b0;
  for (local_24 = 0; local_24 < 0x20; local_24 = local_24 + 1) {
    local_b0.fds_bits[local_24] = 0;
  }
  local_b0.fds_bits[(uint)this->sock_ >> 5] =
       1 << ((byte)this->sock_ & 0x1f) | local_b0.fds_bits[(uint)this->sock_ >> 5];
  local_30.tv_sec = 0;
  local_30.tv_usec = 0;
  iVar1 = select(2,&local_b0,(fd_set *)0x0,(fd_set *)0x0,&local_30);
  return iVar1 != 0;
}

// Address: 0x80ad56c
// Name: nsl::TCPSocket::pollWriteEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:754
// Evidence: ev_0f49fa07d581ffd4cfd2d5813b55199d6e87bf4e032824228d53129465e97760
/* DWARF original prototype: bool pollWriteEvent(TCPSocket * this) */

bool __thiscall nsl::TCPSocket::pollWriteEvent(TCPSocket *this)

{
  int iVar1;
  fd_set local_b0;
  timeval local_30;
  uint local_24;
  fd_set *local_20;
  
                    /* Unresolved local var: FD_SET set@[???]
                       Unresolved local var: timeval waitTimeStr@[???]
                       Unresolved local var: int result@[???]
                       Unresolved local var: uint __i@[???]
                       Unresolved local var: fd_set * __arr@[???] */
  local_20 = &local_b0;
  for (local_24 = 0; local_24 < 0x20; local_24 = local_24 + 1) {
    local_b0.fds_bits[local_24] = 0;
  }
  local_b0.fds_bits[(uint)this->sock_ >> 5] =
       1 << ((byte)this->sock_ & 0x1f) | local_b0.fds_bits[(uint)this->sock_ >> 5];
  local_30.tv_sec = 0;
  local_30.tv_usec = 0;
  iVar1 = select(2,(fd_set *)0x0,&local_b0,(fd_set *)0x0,&local_30);
  return iVar1 != 0;
}

// Address: 0x80ad638
// Name: nsl::TCPSocket::pollErrorEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:774
// Evidence: ev_a066ed9e55a408b6ec3adc275546861ef80769d70b7540b1e104a53b23b7fcb4
/* DWARF original prototype: bool pollErrorEvent(TCPSocket * this) */

bool __thiscall nsl::TCPSocket::pollErrorEvent(TCPSocket *this)

{
  int iVar1;
  fd_set local_b0;
  timeval local_30;
  uint local_24;
  fd_set *local_20;
  
                    /* Unresolved local var: FD_SET set@[???]
                       Unresolved local var: timeval waitTimeStr@[???]
                       Unresolved local var: int result@[???]
                       Unresolved local var: uint __i@[???]
                       Unresolved local var: fd_set * __arr@[???] */
  local_20 = &local_b0;
  for (local_24 = 0; local_24 < 0x20; local_24 = local_24 + 1) {
    local_b0.fds_bits[local_24] = 0;
  }
  local_b0.fds_bits[(uint)this->sock_ >> 5] =
       1 << ((byte)this->sock_ & 0x1f) | local_b0.fds_bits[(uint)this->sock_ >> 5];
  local_30.tv_sec = 0;
  local_30.tv_usec = 0;
  iVar1 = select(2,(fd_set *)0x0,(fd_set *)0x0,&local_b0,&local_30);
  return iVar1 != 0;
}

// Address: 0x80ad704
// Name: nsl::TCPSocket::accept
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:794
// Evidence: ev_a07f8742f8fd92a8c454421fe01a0cf3afa8150309746d2d253952392b009721
/* DWARF original prototype: bool accept(TCPSocket * this, TCPSocket * accepted) */

bool __thiscall nsl::TCPSocket::accept(TCPSocket *this,TCPSocket *accepted)

{
  bool bVar1;
  int iVar2;
  TraceLog *pTVar3;
  int *piVar4;
  socklen_t local_10 [2];
  
                    /* Unresolved local var: socklen_t len@[???] */
  local_10[0] = 0x10;
  iVar2 = ::accept(this->sock_,(sockaddr *)&accepted->adrs_,local_10);
  accepted->sock_ = iVar2;
  if (accepted->sock_ == 0) {
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,4,"accept() returned 0");
  }
  if ((accepted->sock_ < 0) || (accepted->sock_ == -1)) {
    piVar4 = __errno_location();
    iVar2 = *piVar4;
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,4,"Fail: accept(), errno: %d",iVar2);
    bVar1 = false;
  }
  else {
    memcpy(accepted->c_adrs_,&(accepted->adrs_).sin_addr,4);
    accepted->port_ = (accepted->adrs_).sin_port;
    setOptNonBlock(accepted);
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x80ad7e4
// Name: nsl::TCPSocket::getPeerAdrs
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:823
// Evidence: ev_2f37e7b5e43717b1a9ff0b93d90cf6238636ba5e4542db25accd9da4ba37253a
/* DWARF original prototype: uchar * getPeerAdrs(TCPSocket * this) */

uchar * __thiscall nsl::TCPSocket::getPeerAdrs(TCPSocket *this)

{
  return this->c_adrs_;
}

// Address: 0x80ad7f0
// Name: nsl::TCPSocket::getPeerPort
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:828
// Evidence: ev_7dcc829414fa911e8da59413caa318198b0517cea87302a576600f5f52137dd8
/* DWARF original prototype: ushort getPeerPort(TCPSocket * this) */

ushort __thiscall nsl::TCPSocket::getPeerPort(TCPSocket *this)

{
  return this->port_;
}

// Address: 0x80ad7fc
// Name: nsl::TCPSocket::setOptResizeSendBuf
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:833
// Evidence: ev_a01ed781955520a5fd59eba2209768de757c26f36d874448e5edf6cf2b5a2eac
/* DWARF original prototype: bool setOptResizeSendBuf(TCPSocket * this, int size) */

bool __thiscall nsl::TCPSocket::setOptResizeSendBuf(TCPSocket *this,int size)

{
  bool bVar1;
  int iVar2;
  
                    /* Unresolved local var: socklen_t optlen@[???]
                       Unresolved local var: int sndbuf@[???]
                       Unresolved local var: int ret@[???] */
  if (size < 1) {
    bVar1 = false;
  }
  else {
    iVar2 = setsockopt(this->sock_,1,7,&size,4);
    if (iVar2 < 0) {
      bVar1 = false;
    }
    else {
      bVar1 = true;
    }
  }
  return bVar1;
}

// Address: 0x80ad862
// Name: nsl::TCPSocket::setOptResizeRecvBuf
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:868
// Evidence: ev_c46caacb91e831cacad3448cf4e55631b5b2f30ed1d21c8dc2b638656e40b99c
/* DWARF original prototype: bool setOptResizeRecvBuf(TCPSocket * this, int size) */

bool __thiscall nsl::TCPSocket::setOptResizeRecvBuf(TCPSocket *this,int size)

{
  bool bVar1;
  int iVar2;
  
                    /* Unresolved local var: socklen_t optlen@[???]
                       Unresolved local var: int recvBufSize@[???]
                       Unresolved local var: int ret@[???] */
  if (size < 1) {
    bVar1 = false;
  }
  else {
    iVar2 = setsockopt(this->sock_,1,8,&size,4);
    if (iVar2 < 0) {
      bVar1 = false;
    }
    else {
      bVar1 = true;
    }
  }
  return bVar1;
}

// Address: 0x80ad8c8
// Name: nsl::TCPSocket::SetRecvBufSize
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:895
// Evidence: ev_8ca6ec4567e88bfa038c5e06146feb7d7eb179bfc942c901eead88bfe69a5b41
void nsl::TCPSocket::SetRecvBufSize(int bufSize)

{
  msRecvBufSize = bufSize;
  return;
}

// Address: 0x80ad8d6
// Name: nsl::TCPSocket::SetSendBufSize
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:900
// Evidence: ev_2eb9a402caa310d63738520b981d8dbbdffc3d19df75eef2dfab881d1fa73f33
void nsl::TCPSocket::SetSendBufSize(int bufSize)

{
  msSendBufSize = bufSize;
  return;
}

// Address: 0x80ad8e3
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:906
// Evidence: ev_5d054e1b8161142a7c1b02bcd96dcf01bcc0c1e4ae4eb120faf0fe01bebfc3c6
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
  }
  return;
}

// Address: 0x80ad9a5
// Name: _GLOBAL__I__ZN3nsl9TCPSocket14MAX_SEND_RETRYE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Socket.cpp:906
// Evidence: ev_ad5abdc80c964d4d5f3141005e6b0c0ded51a77ce3bccc9592ae381c619eaf18
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl9TCPSocket14MAX_SEND_RETRYE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

