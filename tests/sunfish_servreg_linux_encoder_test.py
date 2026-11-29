"""Observed offset-zero replies against Linux's C encoder/descriptors/topology.
The host shim supplies allocation/types only; it does not replace encoding.
This is source agreement, not a captured Linux payload or modem acceptance.
"""
from pathlib import Path
import ast,hashlib,json,os,re,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/'.cache/sunfish-linux-mainline-ref'
class LinuxEncoder(unittest.TestCase):
 def test_observed_locator_replies(self):
  files={n:(REF/n).read_text()for n in ['drivers/soc/qcom/qmi_encdec.c','drivers/soc/qcom/qcom_pdr_msg.c','drivers/soc/qcom/pdr_internal.h','drivers/soc/qcom/qcom_pd_mapper.c','include/linux/soc/qcom/qmi.h','include/linux/soc/qcom/pdr.h']}
  h=files['include/linux/soc/qcom/qmi.h'];h=h[h.index('struct qmi_header {'):h.index('extern const struct qmi_elem_info qmi_response_type_v01_ei[];')]+ 'extern const struct qmi_elem_info qmi_response_type_v01_ei[];\n'
  p=files['drivers/soc/qcom/pdr_internal.h'];p=p[p.index('#define SERVREG_REGISTER_LISTENER_REQ'):p.index('struct servreg_register_listener_req {')]
  desc=files['drivers/soc/qcom/qcom_pdr_msg.c'];desc=desc[desc.index('static const struct qmi_elem_info'):desc.index('const struct qmi_elem_info servreg_register_listener_req_ei[]')]
  enc=re.sub(r'^#include[^\n]*\n','',files['drivers/soc/qcom/qmi_encdec.c'],flags=re.M)
  mapper=files['drivers/soc/qcom/qcom_pd_mapper.c'];domains=re.search(r'static const struct qcom_pdm_domain_data \*sm7150_domains\[\] = \{.*?\n\};',mapper,re.S).group()
  names=re.findall(r'&(\w+)',domains)
  data=re.search(r'struct qcom_pdm_domain_data \{.*?\n\};',mapper,re.S).group()+'\n'
  for n in names:data+=re.search(r'static const struct qcom_pdm_domain_data '+n+r' = \{.*?\n\};',mapper,re.S).group()+'\n'
  data+=domains
  shim=r'''
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <sys/types.h>
#include <errno.h>
#include <limits.h>
typedef uint8_t u8;typedef uint16_t u16;typedef uint32_t u32;typedef uint64_t u64;
typedef uint16_t __le16;typedef uint32_t __le32;typedef uint64_t __le64;
#define __packed __attribute__((packed))
#define __cpu_to_le16(x) (x)
#define __cpu_to_le32(x) (x)
#define __cpu_to_le64(x) (x)
#define __le16_to_cpu(x) (x)
#define __le32_to_cpu(x) (x)
#define __le64_to_cpu(x) (x)
#define cpu_to_le16(x) (x)
#define GFP_KERNEL 0
#define kzalloc(n,g) calloc(1,n)
#define kfree(p) free(p)
#define ERR_PTR(e) ((void *)(intptr_t)(e))
#define pr_err(...) fprintf(stderr,__VA_ARGS__)
#define EXPORT_SYMBOL_GPL(x)
#define MODULE_DESCRIPTION(x)
#define MODULE_LICENSE(x)
#define U8_MAX UINT8_MAX
#define ETOOSMALL 525
#define SERVREG_NAME_LENGTH 64
'''
  self.assertRegex(files['include/linux/soc/qcom/pdr.h'],r'#define SERVREG_NAME_LENGTH\s+64')
  main=r'''
int main(int argc,char **argv){
 if(argc!=2)return 2;struct servreg_get_domain_list_resp rsp={0};
 rsp.total_domains_valid=1;rsp.db_rev_count_valid=1;rsp.db_rev_count=1;
 for(unsigned i=0;sm7150_domains[i];i++){
  const struct qcom_pdm_domain_data *d=sm7150_domains[i];bool match=!strcmp(argv[1],"tms/servreg");
  for(unsigned j=0;d->services[j];j++)if(!strcmp(argv[1],d->services[j]))match=true;
  if(match){rsp.domain_list_valid=1;struct servreg_location_entry *e=&rsp.domain_list[rsp.domain_list_len++];strcpy(e->name,d->domain);e->instance=d->instance_id;rsp.total_domains++;}
 }
 size_t len=SERVREG_GET_DOMAIN_LIST_RESP_MAX_LEN;unsigned char *b=qmi_encode_message(QMI_RESPONSE,SERVREG_GET_DOMAIN_LIST_REQ,&len,5,servreg_get_domain_list_resp_ei,&rsp);
 if((intptr_t)b<0)return 3;for(size_t i=0;i<len;i++)printf("%02x",b[i]);puts("");free(b);return 0;
}
'''
  rust='#[path='+json.dumps(str(ROOT/'rust/src/qcom_qmi.rs'))+']mod qcom_qmi;\n#[path='+json.dumps(str(ROOT/'rust/src/qcom_servreg.rs'))+']mod qcom_servreg;\n'+r'''fn main(){let n=std::env::args().nth(1).unwrap();let r=qcom_servreg::respond(qcom_servreg::Query{service_name:n.as_bytes(),domain_offset:0});for b in r.optional_tlvs(){print!("{:02x}",b);}println!();}'''
  results={}
  with tempfile.TemporaryDirectory()as tmp:
   t=Path(tmp);(t/'linux.c').write_text(shim+h+p+desc+enc+data+main);(t/'native.rs').write_text(rust)
   subprocess.run(['cc','-std=gnu11','-Wno-gnu-variable-sized-type-not-at-end',str(t/'linux.c'),'-o',str(t/'linux')],check=True)
   subprocess.run(['rustc','+nightly-2026-09-25','--edition=2024','-Adead_code',*[a for f in ['sunfish-servreg-linux-string-length','sunfish-servreg-sm7150-topology','sunfish-servreg-avs-audio']for a in ['--cfg','feature="'+f+'"']],str(t/'native.rs'),'-o',str(t/'native')],check=True)
   for name in ['tms/pdr_enabled','tms/pddump_disabled','avs/audio','tms/servreg','kernel/elf_loader','wlan/fw','gps/gps_service']:
    c=bytes.fromhex(subprocess.check_output([str(t/'linux'),name],text=True));r=bytes.fromhex(subprocess.check_output([str(t/'native'),name],text=True));self.assertEqual(r,c[14:],name)
    if name=='kernel/elf_loader':
     source=(ROOT/'rust/src/qcom_glink_qmi.rs').read_text();literal=re.search(r'const LINUX_ELF_BODY[^=]*=\s*(b"(?:[^"\\]|\\.)*")',source).group(1);self.assertEqual(c[7:],ast.literal_eval(literal))
    results[name]={'bytes':len(c),'sha256':hashlib.sha256(c).hexdigest()}
   if path:=os.getenv('SUNFISH_SERVREG_ENCODER_RESULT'):
    Path(path).write_text(json.dumps({'source_sha256':{str(REF/n):hashlib.sha256(s.encode()).hexdigest()for n,s in files.items()},'replies':results,'offset':0,'linux_algorithm_unchanged':True,'physical_linux_payload':False,'host_shim_sha256':hashlib.sha256(shim.encode()).hexdigest()},indent=2)+'\n')
  print('Linux C encoder, original descriptors and SM7150 topology agree for seven offset-zero native replies; ELF body constant also matches.')
if __name__=='__main__':unittest.main()
