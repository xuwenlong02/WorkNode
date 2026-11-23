/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x808a9d4
// Name: main
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/ServerLibrary2.0.cpp:14
// Evidence: ev_980f8efed881c5bdff335d1875e4b28c9b585e39c5ab12d4841fc7e2f6f0d2d2
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */

int main(int argc,char **argv)

{
  _func_int_varargs *p_Var1;
  LinuxService *this;
  char *ServiceName;
  undefined4 uVar2;
  __normal_iterator<char*,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
  local_4c;
  __normal_iterator<char*,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
  it;
  string gService_name;
  binder2nd<std::equal_to<char>_> local_40;
  char local_3e;
  equal_to<char> local_3d;
  __normal_iterator<char*,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
  local_3c;
  __normal_iterator<char*,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
  local_38;
  basic_string<char,_std::char_traits<char>,_std::allocator<char>_> local_34;
  allocator<char> local_2d;
  __normal_iterator<char*,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
  local_2c;
  LinuxService *local_28;
  App *pApp;
  Exception *e;
  int *local_18;
  
  local_18 = &argc;
  puts("_S_MOD_DB_RECONNECT_FOR_AUCTION_TAIWAN_");
  puts("_S_MOD_USE_MYSQL_OPT_RECONNECT_");
  std::allocator<char>::allocator();
                    /* try { // try from 0808aa26 to 0808aa2a has its CatchHandler @ 0808aa2d */
  std::string::string(&it,argv[3],(allocator *)((int)&gService_name._M_dataplus._M_p + 3));
  std::allocator<char>::~allocator((allocator<char> *)((int)&gService_name._M_dataplus._M_p + 3));
  local_3e = ' ';
                    /* try { // try from 0808aa68 to 0808aabb has its CatchHandler @ 0808abd9 */
  std::bind2nd<std::equal_to<char>,_char>(&local_40,&local_3d,&local_3e);
  std::string::end();
  std::string::begin();
  std::
  remove_if<__gnu_cxx::__normal_iterator<char*,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>,_std::binder2nd<std::equal_to<char>_>_>
            (&local_4c,local_38,local_3c,local_40);
  std::allocator<char>::allocator();
                    /* try { // try from 0808aad7 to 0808aafe has its CatchHandler @ 0808ab35 */
  std::string::begin();
  std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>::
  basic_string<__gnu_cxx::__normal_iterator<char*,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
            (&local_34,local_2c,local_4c,&local_2d);
                    /* try { // try from 0808ab0c to 0808ab10 has its CatchHandler @ 0808ab13 */
  std::string::operator=(&it,&local_34);
                    /* try { // try from 0808ab2e to 0808ab32 has its CatchHandler @ 0808ab35 */
  std::string::~string(&local_34);
  std::allocator<char>::~allocator(&local_2d);
                    /* try { // try from 0808ab5f to 0808ab63 has its CatchHandler @ 0808abd9 */
  this = operator_new(0x734);
                    /* try { // try from 0808ab6b to 0808ab6f has its CatchHandler @ 0808ab72 */
  App::App((App *)this);
  local_28 = this;
                    /* try { // try from 0808ab8d to 0808abd6 has its CatchHandler @ 0808abd9 */
  ServiceName = (char *)std::string::c_str();
  nsl::LinuxService::processCommandLine(local_28,argc,argv,ServiceName,true);
  p_Var1 = (local_28->super_IPlatform)._vptr_IPlatform[6];
  uVar2 = std::string::c_str();
  (*p_Var1)(local_28,uVar2);
                    /* try { // try from 0808abf4 to 0808abf8 has its CatchHandler @ 0808abfe */
  std::string::~string(&it);
  return 0;
}

// Address: 0x808acd6
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/ServerLibrary2.0.cpp:62
// Evidence: ev_e0a56435bab3e300253d26fa2bfb1be70dcd908304fe990a3a24c0b5e16e8ea5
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
    if (nsl::GlobalInstance<Auction>::sync == '\0') {
      nsl::GlobalInstance<Auction>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Auction>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Auction>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<StatisticsCollector>::sync == '\0') {
      nsl::GlobalInstance<StatisticsCollector>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<StatisticsCollector>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<StatisticsCollector>::sync,&__dso_handle);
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

// Address: 0x808ae4f
// Name: _GLOBAL__I_handlerFor_GA_
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/ServerLibrary2.0.cpp:62
// Evidence: ev_b9e4d8d0d928bb38d37909b9fb3cc0b2b90affba19074408eeeaa1835a06d561
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I_handlerFor_GA_(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

