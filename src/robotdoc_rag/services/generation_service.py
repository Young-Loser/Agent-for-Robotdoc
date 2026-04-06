from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration

from ..paths import get_project_root


@dataclass(frozen=True)
class GenerationCase:
    query_id: str
    query_type: str | None
    question: str
    final_strategy: str | None
    final_answer: str | None
    raw_case: dict[str, Any]


class GenerationService:
    """Stable access to generation artifacts for runtime and future agent tools."""

    MODEL_NAME = "Qwen/Qwen2.5-VL-3B-Instruct"

    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root = project_root or get_project_root()
        self.default_multistrategy_file = self.project_root / "outputs" / "generator_cases" / "multistrategy_generator_results.json"
        self.default_minimal_file = self.project_root / "outputs" / "generator_cases" / "minimal_generator_results.json"
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.hf_cache_root = Path.home() / ".cache" / "huggingface" / "hub"
        self._model = None
        self._processor = None

    def load_cases(self, path: Path | None = None) -> list[GenerationCase]:
        data = self._load_json_array(path or self.default_multistrategy_file)
        return [self._to_case(item) for item in data]

    def get_case(self, query_id: str, path: Path | None = None) -> GenerationCase:
        for case in self.load_cases(path):
            if case.query_id == query_id:
                return case
        raise KeyError(f"Generation case not found for query id: {query_id}")

    def find_case(
        self,
        *,
        query_id: str | None = None,
        question: str | None = None,
        path: Path | None = None,
    ) -> GenerationCase:
        for case in self.load_cases(path):
            if query_id and case.query_id == query_id:
                return case
            if question and case.question == question:
                return case
        details = {"query_id": query_id, "question": question}
        raise KeyError(f"Generation case not found for lookup: {details}")

    def summarize_cases(self, path: Path | None = None) -> dict[str, Any]:
        cases = self.load_cases(path)
        strategy_counts: dict[str, int] = {}
        for case in cases:
            strategy = case.final_strategy or "unknown"
            strategy_counts[strategy] = strategy_counts.get(strategy, 0) + 1
        return {
            "num_cases": len(cases),
            "strategy_counts": strategy_counts,
            "artifact_path": str(path or self.default_multistrategy_file),
        }

    def run_multistrategy_generation(self, extra_args: list[str] | None = None) -> int:
        cmd = [
            sys.executable,
            str(self.project_root / "scripts" / "generation" / "minimal_multimodal_generator.py"),
        ]
        if extra_args:
            cmd.extend(extra_args)
        completed = subprocess.run(cmd, cwd=self.project_root)
        return completed.returncode

    def generate_live_answer(
        self,
        *,
        question: str,
        image_paths: list[str],
        strategy: str,
        allow_online_model_load: bool = False,
    ) -> dict[str, Any]:
        if not image_paths:
            raise ValueError("image_paths must not be empty for live generation")

        model, processor = self._load_model(allow_online_model_load=allow_online_model_load)
        if strategy == "single_page":
            image_path = Path(image_paths[0])
            answer = self._run_qwen(
                model,
                processor,
                [
                    {"type": "image", "image": str(image_path)},
                    {"type": "text", "text": self._format_prompt(question, mode="single")},
                ],
            ).strip()
            return {
                "answer": self._extract_answer_text(answer),
                "raw_answer": answer,
                "image_paths": [str(image_path)],
                "strategy": strategy,
            }

        content = []
        for idx, image_path in enumerate(image_paths, start=1):
            content.append({"type": "image", "image": str(image_path)})
            content.append({"type": "text", "text": f"Page {idx}."})
        content.append({"type": "text", "text": self._format_prompt(question, mode="joint")})
        answer = self._run_qwen(model, processor, content).strip()
        return {
            "answer": self._extract_answer_text(answer),
            "raw_answer": answer,
            "image_paths": [str(path) for path in image_paths],
            "strategy": strategy,
        }

    @staticmethod
    def _load_json_array(path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            raise FileNotFoundError(f"Missing generation artifact: {path}")
        with path.open("r", encoding="utf-8") as f:
            payload = json.load(f)
        if not isinstance(payload, list):
            raise TypeError(f"Expected JSON array in {path}")
        return payload

    @staticmethod
    def _to_case(item: dict[str, Any]) -> GenerationCase:
        final_choice = item.get("final_choice") or {}
        return GenerationCase(
            query_id=str(item.get("query_id", "")),
            query_type=item.get("query_type"),
            question=str(item.get("question", "")),
            final_strategy=final_choice.get("selected_strategy"),
            final_answer=final_choice.get("selected_answer"),
            raw_case=item,
        )

    def _load_model(self, *, allow_online_model_load: bool = False):
        if self._model is not None and self._processor is not None:
            return self._model, self._processor

        load_path = self._resolve_model_path(self.MODEL_NAME) if not allow_online_model_load else self.MODEL_NAME
        self._model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            load_path,
            torch_dtype=torch.bfloat16 if self.device == "cuda" else torch.float32,
            device_map="auto",
            local_files_only=not allow_online_model_load,
        )
        self._processor = AutoProcessor.from_pretrained(
            load_path,
            local_files_only=not allow_online_model_load,
        )
        return self._model, self._processor

    def _resolve_model_path(self, model_name: str) -> str:
        repo_dir = self.hf_cache_root / f"models--{model_name.replace('/', '--')}" / "snapshots"
        if not repo_dir.exists():
            return model_name
        snapshots = sorted([path for path in repo_dir.iterdir() if path.is_dir()])
        if not snapshots:
            return model_name
        return str(snapshots[-1])

    def _run_qwen(self, model, processor, content_blocks: list[dict], max_new_tokens: int = 256) -> str:
        from qwen_vl_utils import process_vision_info

        messages = [{"role": "user", "content": content_blocks}]
        text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        image_inputs, video_inputs = process_vision_info(messages)
        inputs = processor(
            text=[text],
            images=image_inputs,
            videos=video_inputs,
            padding=True,
            return_tensors="pt",
        )
        inputs = {key: value.to(model.device) for key, value in inputs.items()}
        generated_ids = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        generated_ids_trimmed = [
            out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs["input_ids"], generated_ids)
        ]
        return processor.batch_decode(
            generated_ids_trimmed,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        )[0]

    @staticmethod
    def _format_prompt(question: str, mode: str) -> str:
        fact_instruction = (
            "If the question asks for a numeric value, specification, component list, or exact fact, "
            "quote only what is directly supported by the page image. "
            "Do not invent values or borrow facts from another product."
        )
        base = (
            "You are answering from robot manuals and datasheets.\n"
            "Use only the visible evidence in the provided page image(s).\n"
            "If the answer is not clearly supported, say 'Not enough evidence on this page.'\n"
            f"{fact_instruction}\n"
            "Keep the answer short and factual."
        )
        if mode == "joint":
            return (
                f"{base}\n"
                "When multiple pages are provided, synthesize only if the pages support the same answer.\n"
                f"Question: {question}"
            )
        return f"{base}\nQuestion: {question}"

    @staticmethod
    def _extract_answer_text(text: str) -> str:
        cleaned = text.strip()
        answer_tag_match = re.search(
            r"(?is)<one concise answer>\s*(.*?)\s*(?:</one(?:\s+concise\s+answer)?>|<confidence>|$)",
            cleaned,
        )
        if answer_tag_match:
            cleaned = answer_tag_match.group(1).strip()
        answer_line_match = re.search(r"(?is)answer\s*:\s*(.*?)(?:\n\s*confidence\s*:|$)", cleaned)
        if answer_line_match:
            cleaned = answer_line_match.group(1).strip()
        cleaned = re.sub(r"(?is)</?one\s+concise\s+answer>", "", cleaned)
        cleaned = re.sub(r"(?is)</?confidence>", "", cleaned)
        cleaned = re.sub(r"(?im)^answer\s*:\s*", "", cleaned)
        cleaned = re.sub(r"(?im)^confidence\s*:\s*[0-9]+(?:\.[0-9]+)?\s*$", "", cleaned)
        lines = [line.strip() for line in cleaned.splitlines()]
        return "\n".join(line for line in lines if line).strip()
