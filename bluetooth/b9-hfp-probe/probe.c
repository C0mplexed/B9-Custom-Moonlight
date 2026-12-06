/* Experimental LG B9 HFP probe. Original code, ARM EABI32. No kernel patches.
 * ABI derived from B9 disassembly + AOSP bt_hf.h (89c7452).
 * Intentionally not linked against a modern glibc: resolved by TV's loader.
 */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
typedef unsigned long size_t;
typedef long ssize_t;
typedef unsigned long pthread_t;
extern int pthread_create(pthread_t *, const void *, void *(*)(void *), void *);
extern int pthread_detach(pthread_t);
extern int open(const char *, int, ...), close(int), unlink(const char *), access(const char *, int);
extern ssize_t read(int, void *, size_t), write(int, const void *, size_t), readlink(const char *, char *, size_t);
extern char *getenv(const char *);
extern int strcmp(const char *, const char *), memcmp(const void *, const void *, size_t), snprintf(char *, size_t, const char *, ...);
extern size_t strlen(const char *);
extern int usleep(unsigned int);
extern int *__errno_location(void);
struct timeval { long sec, usec; };
extern int gettimeofday(struct timeval *, void *);
struct pollfd { int fd; short events, revents; };
extern int poll(struct pollfd *, unsigned long, int);
struct phdr { u32 type, offset, vaddr, paddr, filesz, memsz, flags, align; };
struct phinfo { u32 base; const char *name; const struct phdr *phdr; u16 count; };
extern int dl_iterate_phdr(int (*)(struct phinfo *, size_t, void *), void *);
#define DIR "/tmp/b9hfp/"
#define RDONLY 0
#define WRONLY 1
#define CREAT 0100
#define EXCL 0200
#define NONBLOCK 04000
#define HAL_TABLE 0x1b511cU
#define CALLBACK_GLOBAL 0x1be0a8U
#define GET_PROFILE 0x739dU
#define AT_OK 1
#define AT_ERROR 0
#define LOAD(x) __atomic_load_n(&(x), __ATOMIC_ACQUIRE)
#define STORE(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELEASE)
typedef struct { u8 bytes[6]; } bdaddr;
struct callbacks {
 size_t size;
 void (*conn)(int,bdaddr*); void (*audio)(int,bdaddr*); void (*vr)(int,bdaddr*);
 void (*answer)(bdaddr*); void (*hangup)(bdaddr*); void (*volume)(int,int,bdaddr*);
 void (*dial)(char*,bdaddr*); void (*dtmf)(char,bdaddr*); void (*nrec)(int,bdaddr*);
 void (*wbs)(int,bdaddr*); void (*chld)(int,bdaddr*); void (*cnum)(bdaddr*);
 void (*cind)(bdaddr*); void (*cops)(bdaddr*); void (*clcc)(bdaddr*);
 void (*unknown)(char*,bdaddr*); void (*key)(bdaddr*);
};
struct hfp {
 size_t size; int (*init)(struct callbacks*,int);
 int (*connect)(bdaddr*); int (*disconnect)(bdaddr*);
 int (*connect_audio)(bdaddr*); int (*disconnect_audio)(bdaddr*);
 int (*start_vr)(bdaddr*); int (*stop_vr)(bdaddr*);
 int (*volume)(int,int,bdaddr*); int (*device_status)(int,int,int,int);
 int (*cops)(const char*,bdaddr*); int (*cind)(int,int,int,int,int,int,int,bdaddr*);
 int (*formatted)(const char*,bdaddr*); int (*at)(int,int,bdaddr*);
 int (*clcc)(int,int,int,int,int,const char*,int,bdaddr*);
 int (*phone)(int,int,int,const char*,int,bdaddr*); /* unused; vendor signature not verified */
 void (*cleanup)(void); int (*wbs)(bdaddr*,int);
};
_Static_assert(sizeof(void*)==4,"ARM32 only");
_Static_assert(sizeof(struct hfp)==72,"HFP table");
_Static_assert(sizeof(struct callbacks)==72,"callback table");
_Static_assert(__builtin_offsetof(struct callbacks,wbs)==40,"WBS offset");
_Static_assert(__builtin_offsetof(struct callbacks,key)==68,"key offset");
static const struct hfp *hf;
static bdaddr target;
static int conn_state=-1,audio_state=-1,foreign_audio=0,armed=0,audio_generation=0;
static int wait_seconds=300, stable_seconds=10, capture_seconds=30;
static int logfd=-1;
static void logn(const char *s,int a,int b) {
 struct timeval t; gettimeofday(&t,0);
 char out[192]; int n=snprintf(out,sizeof(out),"[%ld.%06ld] %s %d %d\n",t.sec,t.usec,s,a,b);
 if(logfd>=0 && n>0 && n<(int)sizeof(out)) (void)write(logfd,out,(size_t)n);
}
static int selected(bdaddr *a) {return a && !memcmp(a,&target,6);}
static void cb_conn(int v,bdaddr*a){if(selected(a)){STORE(conn_state,v);logn("connection",v,0);} else logn("other connection (ignored)",v,0);}
static void cb_audio(int v,bdaddr*a){if(selected(a)){if(__atomic_exchange_n(&audio_state,v,__ATOMIC_ACQ_REL)!=v)__atomic_add_fetch(&audio_generation,1,__ATOMIC_ACQ_REL);logn("audio",v,0);}else if(v!=0){STORE(foreign_audio,1);logn("other audio; abort capture",v,0);}}
static void reply(bdaddr*a,int ok){if(selected(a)&&LOAD(armed))logn("AT response",hf->at(ok,0,a),ok);}
static void cb_vr(int v,bdaddr*a){(void)v;reply(a,AT_ERROR);}
static void cb_answer(bdaddr*a){reply(a,AT_ERROR);}
static void cb_hangup(bdaddr*a){reply(a,AT_ERROR);}
static void cb_volume(int kind,int v,bdaddr*a){if(selected(a))logn("volume (ignored)",kind,v);}
static void cb_dial(char*s,bdaddr*a){(void)s;reply(a,AT_ERROR);}
static void cb_dtmf(char c,bdaddr*a){(void)c;reply(a,AT_ERROR);}
static void cb_nrec(int v,bdaddr*a){if(selected(a))logn("NREC",v,0);}
static void cb_wbs(int v,bdaddr*a){if(selected(a))logn("WBS",v,0);}
static void cb_chld(int v,bdaddr*a){(void)v;reply(a,AT_ERROR);}
static void cb_cnum(bdaddr*a){reply(a,AT_OK);}
static void cb_cind(bdaddr*a){if(selected(a)&&LOAD(armed))logn("CIND",hf->cind(0,0,0,6,0,0,5,a),0);}
static void cb_cops(bdaddr*a){if(selected(a)&&LOAD(armed))logn("COPS",hf->cops("",a),0);}
static void cb_clcc(bdaddr*a){if(selected(a)&&LOAD(armed))logn("CLCC",hf->clcc(0,0,0,0,0,"",129,a),0);}
static void cb_unknown(char*s,bdaddr*a){(void)s;reply(a,AT_ERROR);}
static void cb_key(bdaddr*a){if(selected(a))logn("HSP key (ignored)",0,0);}
static struct callbacks cb={sizeof(cb),cb_conn,cb_audio,cb_vr,cb_answer,cb_hangup,cb_volume,cb_dial,cb_dtmf,cb_nrec,cb_wbs,cb_chld,cb_cnum,cb_cind,cb_cops,cb_clcc,cb_unknown,cb_key};
static int hex(char c){if(c>='0'&&c<='9')return c-'0';if(c>='A'&&c<='F')return c-'A'+10;if(c>='a'&&c<='f')return c-'a'+10;return -1;}
static int parse(const char*s){if(!s||strlen(s)!=17)return 0;for(int i=0;i<6;i++){int x=hex(s[3*i]),y=hex(s[3*i+1]);if(x<0||y<0||(i<5&&s[3*i+2]!=':'))return 0;target.bytes[i]=(u8)((x<<4)|y);}return 1;}
static int contains(const struct phinfo*p,u32 off,u32 len,u32 flags){for(u32 i=0;i<p->count;i++){const struct phdr*h=&p->phdr[i];if(h->type==1&&(h->flags&flags)==flags&&off>=h->vaddr&&len<=h->memsz&&off-h->vaddr<=h->memsz-len)return 1;}return 0;}
static int find_hal(struct phinfo*p,size_t n,void*arg){(void)n;const char*s=p->name;if(!s)return 0;size_t l=strlen(s);const char*tail="/libbluetooth.default.so";size_t t=strlen(tail);if(l<t||strcmp(s+l-t,tail))return 0;
 if(contains(p,HAL_TABLE,72,4)&&contains(p,CALLBACK_GLOBAL,4,6)&&contains(p,GET_PROFILE&~1U,2,5))*(u32*)arg=p->base;
 return 1;}
static int stop(void){return access(DIR "stop",0)==0||LOAD(foreign_audio);}
static int wait_state(int*state,int want,int seconds){for(int i=0;i<seconds*10;i++){if(stop())return 0;if(LOAD(*state)==want)return 1;usleep(100000);}return 0;}
static int before_deadline(const struct timeval *deadline){struct timeval t;gettimeofday(&t,0);return t.sec<deadline->sec||(t.sec==deadline->sec&&t.usec<deadline->usec);}
static int env_seconds(const char *name,int def) {
 const char *s=getenv(name); int v=0;
 if(!s||!*s)return def;
 for(;*s;s++){if(*s<'0'||*s>'9'||v>3600)return -1;v=v*10+(*s-'0');}
 return v>=1&&v<=3600?v:-1;
}
static int stable_audio(void) {
 int generation=LOAD(audio_generation);
 logn("stabilizing seconds",stable_seconds,0);
 for(int i=0;i<stable_seconds*10;i++) {
  if(stop()||LOAD(audio_state)!=2||LOAD(audio_generation)!=generation)return 0;
  usleep(100000);
 }
 return !stop()&&LOAD(audio_state)==2&&LOAD(audio_generation)==generation;
}
static int capture(void){int fd=-1,out=-1,total=0,err=0,failed=0;int generation=LOAD(audio_generation);char buf[4096];
 /* O_NONBLOCK does not guarantee every vendor ioctl/semaphore is nonblocking. */
 fd=open("/dev/stpbt_sco",RDONLY|NONBLOCK);if(fd<0){logn("SCO open failed",*__errno_location(),0);return 0;}
 out=open(DIR "capture.raw",WRONLY|CREAT|EXCL,0600);if(out<0){logn("capture file failed",*__errno_location(),0);close(fd);return 0;}
 struct timeval deadline;gettimeofday(&deadline,0);deadline.sec+=capture_seconds;
 logn("capture start seconds",capture_seconds,0);
 /* First read activates isochronous reception; do not wait in poll before first read. */
 while(before_deadline(&deadline)&&!stop()&&LOAD(audio_state)==2&&LOAD(audio_generation)==generation&&total<16*1024*1024){
  ssize_t n=read(fd,buf,sizeof(buf));
  if(n>0){if(stop()||LOAD(audio_state)!=2||LOAD(audio_generation)!=generation)break;ssize_t w=write(out,buf,(size_t)n);if(w!=n){logn("capture write failed",(int)w,(int)n);failed=1;break;}total+=(int)n;}
  else if(n<0&&(err=*__errno_location())!=11&&err!=4){logn("SCO read failed",err,0);failed=1;break;}
  else {struct pollfd p={fd,1,0};(void)poll(&p,1,100);usleep(10000);}
 }
 close(out);close(fd);logn("capture bytes",total,0);
 return !failed&&!stop()&&LOAD(audio_state)==2&&LOAD(audio_generation)==generation&&!before_deadline(&deadline)&&total>0;
}
static void *worker(void*unused){(void)unused;u32 base=0;int initialized=0,requested=0,success=0;
 const u32 expected[17]={0x71fe5,0x72201,0x72291,0x72381,0x72495,0x72585,0x726d1,0x7281d,0x72965,0x72a3d,0x72b6d,0x72d09,0x72e39,0x72f25,0x73131,0x73d31,0x73dad};
 logn("probe loaded",0,0);
 for(int i=0;i<300&&!stop();i++){base=0;dl_iterate_phdr(find_hal,&base);if(base){const u32 *table=(const u32*)(base+HAL_TABLE);if(table[0]!=72){logn("bad table size",table[0],0);goto done;}for(int j=0;j<17;j++)if(table[j+1]!=base+expected[j]){logn("table mismatch slot",j+1,(int)(table[j+1]-base));goto done;}
  const struct hfp *(*get)(const char*)=(void*)(base+GET_PROFILE);hf=get("handsfree");if(hf==(const void*)table)break;if(hf){logn("unexpected profile pointer",0,0);goto done;}}
 usleep(100000);}
 if(!hf||stop()){logn("HAL not ready or stopped",0,0);goto done;}
 if(*(void* volatile*)(base+CALLBACK_GLOBAL)){logn("existing HFP owner: refuse",0,0);goto done;}
 if(!getenv("B9_HFP_ACTIVE")||strcmp(getenv("B9_HFP_ACTIVE"),"yes")){logn("ABI check passed, no HFP init",0,0);success=1;goto done;}
 wait_seconds=env_seconds("B9_WAIT_SECONDS",300);
 stable_seconds=env_seconds("B9_STABLE_SECONDS",10);
 capture_seconds=env_seconds("B9_CAPTURE_SECONDS",30);
 if(wait_seconds<0||stable_seconds<0||capture_seconds<0){logn("invalid time setting",0,0);goto done;}
 logn("waiting for start seconds",wait_seconds,0);
 for(int i=0;i<wait_seconds*10&&!stop()&&access(DIR "start",0)!=0;i++)usleep(100000);
 if(stop()){logn("stopped before start",0,0);goto done;}
 if(access(DIR "start",0)!=0){logn("manual start timeout",0,0);goto done;}
 unlink(DIR "start");logn("manual start received",0,0);
 /* Another owner may have registered during the manual wait. */
 if(*(void* volatile*)(base+CALLBACK_GLOBAL)){logn("existing HFP owner after wait: refuse",0,0);goto done;}
 STORE(armed,1);int rc=hf->init(&cb,1);logn("init",rc,0);if(rc)goto done;initialized=1;
 for(int i=0;i<30&&!stop();i++)usleep(100000);
 if(stop())goto done;
 rc=hf->connect(&target);logn("connect",rc,0);if(rc)goto done;requested=1;
 if(!wait_state(&conn_state,3,20)){logn("SLC timeout",LOAD(conn_state),0);goto done;}
 /* Default codec negotiation; do not force or infer encoding. */
 if(LOAD(audio_state)!=2){rc=hf->connect_audio(&target);logn("connect_audio",rc,0);if(rc)goto done;}
 if(!wait_state(&audio_state,2,12)){logn("audio timeout",LOAD(audio_state),0);goto done;}
 if(!stable_audio()){logn("audio lost during stabilization or stopped",LOAD(audio_state),0);goto done;}
 success=capture();
 done:
 if(initialized&&requested){if(LOAD(audio_state)==2||LOAD(audio_state)==1){logn("disconnect_audio",hf->disconnect_audio(&target),0);usleep(500000);}logn("disconnect",hf->disconnect(&target),0);}
 /* Keep callbacks resident until the normal service is restarted. No cleanup race. */
 STORE(armed,0);logn("DONE",initialized,requested);int d=open(DIR "done",WRONLY|CREAT|EXCL,0600);if(d>=0){const char *result=success?"ok\n":"error\n";(void)write(d,result,strlen(result));close(d);}return 0;
}
__attribute__((constructor)) static void start(void){char exe[256];ssize_t n=readlink("/proc/self/exe",exe,sizeof(exe)-1);if(n<=0||n>=(ssize_t)sizeof(exe))return;exe[n]=0;
 if(strcmp(exe,"/usr/sbin/webos-bluetooth-service"))return;
 const char *mode=getenv("B9_HFP_PROBE");if(!mode||strcmp(mode,"1")||!parse(getenv("B9_HFP_MAC")))return;
 /* One-shot even if Upstart respawns after a crash. */
 if(unlink(DIR "arm")!=0)return;
 logfd=open(DIR "probe.log",WRONLY|CREAT|EXCL,0600);if(logfd<0)return;
 pthread_t t;int rc=pthread_create(&t,0,worker,0);if(!rc)pthread_detach(t);else logn("pthread_create failed",rc,0);
}
