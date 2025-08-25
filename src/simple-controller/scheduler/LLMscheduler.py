import torch
import time
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
from models import Machine, Carrier, Shelf
from utils.greedy import RandomGreddy
from utils.promptConvert import json_to_prompt
from utils.statusManager import StatusManager

class QwenLoraPredictor:
    def __init__(self, base_model_path: str, adapter_path: str, tags: dict[str, list[str]]):
        """
        初始化模型和 tokenizer
        """
        self.tokenizer = AutoTokenizer.from_pretrained(
            base_model_path, trust_remote_code=True, local_files_only=True
        )

        self.model = AutoModelForCausalLM.from_pretrained(
            base_model_path,
            torch_dtype=torch.float16,
            device_map="auto",
            trust_remote_code=True,
            local_files_only=True
        )
        
        self.tags: dict[str, list[str]] = tags
        self.machines: dict[str, Machine] = []
        self.carriers: dict[str, Carrier] = []
        self.shelves: dict[str, Shelf] = []

        self.random_greedy = RandomGreddy(self.tags)
        
        # self.model = PeftModel.from_pretrained(
        #     self.model,
        #     adapter_path,
        #     local_files_only=True
        # )
        self.model.eval()

    def predict(self, instruction: str, input_text: str, max_new_tokens: int = 64, log=False) -> str:
        """
        根据 instruction 和 input_text 返回 assistant 的输出，并记录首字延迟和总输出时间
        """
        prompt = (
            f"<|im_start|>system\n现在你是一名工厂调度师。<|im_end|>\n"
            f"<|im_start|>user\n{instruction + input_text}<|im_end|>\n"
            f"<|im_start|>assistant\n"
        )

        # 构造输入
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)

        # 推理开始时间
        total_start = time.time()
        first_token_logged = False

        # 推理
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                top_p=0.9,
                temperature=0.8,
                pad_token_id=self.tokenizer.pad_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
                output_scores=True,
                return_dict_in_generate=True
            )

        total_end = time.time()

        # 提取生成内容
        generated_ids = outputs.sequences[0]
        decoded = self.tokenizer.decode(generated_ids, skip_special_tokens=False)

        # 计算首字延迟（通过 score 返回判断）
        if hasattr(outputs, "scores") and outputs.scores:
            first_token_latency = outputs.scores[0].cpu().tolist()  # 第一个 token 的 logits 推理时间
            first_token_time = "（粗略估计，见日志）"
        else:
            first_token_time = "无法获取"

        # 打印日志
        if log:
            print(f"[LOG] Total generation time: {total_end - total_start:.3f} 秒")
            print(f"[LOG] First token latency: {first_token_time}")

        # 提取 assistant 输出
        return decoded.split("<|im_start|>assistant\n")[-1].split("<|im_end|>")[0].strip()
    
    def __call__(self, state: StatusManager):
        self.machines = state.machines
        self.shelves = state.shelves
        self.carriers = state.carriers
        self.random_greedy.update(self.machines, self.shelves, self.carriers)
        try:
            result = self.predict(
                instruction="根据当前工厂生产情况规划下一步行动",
                input_text=json_to_prompt(state.json()),
                log=True
            )
        except Exception as e:
            print(f"Error: {e}")