from local_model import MODEL
from download_model import TARGET,verify
if __name__=='__main__':
    print('模型文件校验',verify(TARGET),flush=True)
    print('模型与推理环境可用',MODEL.installed(),flush=True)
    print('受限决策',MODEL.call('只能选择一个操作。','缺少关键定义，需要补查还是作答？',['补查','作答'],8),flush=True)
    print('生成测试',MODEL.call('用中文简短回答。','数据结构中，队列的出入顺序是什么？',limit=60),flush=True)
