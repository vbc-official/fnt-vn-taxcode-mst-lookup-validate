#!/usr/bin/env python3
"""Python runner and input validator for fnt-vn-taxcode-mst-lookup-validate."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "411",
  "slug": "fnt-vn-taxcode-mst-lookup-validate",
  "title": "Kiểm tra định dạng và tra cứu thông tin Mã số thuế doanh nghiệp tự động",
  "description": "Xây dựng bộ kiểm tra tính hợp lệ Mã số thuế (MST) doanh nghiệp Việt Nam theo thuật toán chữ số kiểm tra (Check Digit) và tích hợp tra cứu thông tin tên công ty, địa chỉ, trạng thái hoạt động có cache.",
  "category": "Tích hợp Web/App & Fintech Việt Nam",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Chuỗi Mã số thuế đầu vào",
      "detail": "Chuỗi MST người dùng nhập (có thể chứa khoảng trắng hoặc dấu gạch ngang ở định dạng 10-3)."
    },
    {
      "field": "Nguồn API tra cứu thông tin",
      "detail": "Endpoint tra cứu MST uy tín (ví dụ api.vietqr.io/v2/business/{taxCode} hoặc API nội bộ/nhà cung cấp HĐĐT)."
    },
    {
      "field": "Chính sách Cache & Rate Limit",
      "detail": "Thời gian lưu cache kết quả tra cứu (thường 7-30 ngày cho thông tin tên/địa chỉ) và giới hạn gọi API."
    },
    {
      "field": "Chính sách xử lý MST chi nhánh",
      "detail": "Cách xử lý khi người dùng nhập MST 13 số dạng 0101234567-001 hoặc 0101234567001."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Làm sạch và chuẩn hóa chuỗi MST đầu vào",
      "actions": [
        "Loại bỏ khoảng trắng đầu cuối; chuẩn hóa MST 13 số về dạng có dấu gạch ngang chuẩn XXXXXXXXXX-YYY nếu hệ thống yêu cầu.",
        "Kiểm tra độ dài: chỉ chấp nhận đúng 10 chữ số hoặc 13 chữ số (10 chữ số + '-' + 3 chữ số từ 001 đến 999)."
      ]
    },
    {
      "stepTitle": "Kiểm tra thuật toán chữ số kiểm tra (Check Digit N10)",
      "actions": [
        "Lấy 9 chữ số đầu tiên nhân lần lượt với bộ trọng số [31, 29, 23, 19, 17, 13, 7, 5, 3] và tính tổng S.",
        "Tính chữ số kiểm tra kỳ vọng: checkDigit = 10 - (S % 11); nếu checkDigit === 10 thì MST không hợp lệ (hoặc xử lý theo quy tắc riêng), đối chiếu với chữ số thứ 10."
      ]
    },
    {
      "stepTitle": "Tra cứu thông tin doanh nghiệp có Cache & Circuit Breaker",
      "actions": [
        "Kiểm tra trong Redis/DB cache theo khóa mst:{taxCode}; nếu có và còn hạn thì trả về ngay để tránh bị rate limit.",
        "Nếu cache miss, gọi API tra cứu với timeout <= 3 giây; nếu API ngoài lỗi hoặc quá tải, cho phép người dùng nhập tay tên/địa chỉ công ty chứ không chặn cứng luồng checkout."
      ]
    },
    {
      "stepTitle": "Kiểm tra trạng thái hoạt động của doanh nghiệp",
      "actions": [
        "Kiểm tra trường trạng thái trả về từ API (ví dụ: Đang hoạt động vs Ngừng hoạt động / Đã đóng mã số thuế).",
        "Hiển thị cảnh báo rõ ràng nếu doanh nghiệp đang ngừng hoạt động hoặc tạm nghỉ kinh doanh có thời hạn để kế toán tránh xuất hóa đơn rủi ro."
      ]
    },
    {
      "stepTitle": "Đồng bộ và chuẩn hóa dữ liệu lưu trữ",
      "actions": [
        "Lưu thông tin tên công ty viết hoa chuẩn xác theo giấy phép đăng ký kinh doanh để dùng cho xuất Hóa đơn điện tử.",
        "Cung cấp nút 'Cập nhật lại thông tin từ Thuế' để làm mới cache khi doanh nghiệp mới đổi tên hoặc đổi địa chỉ trụ sở."
      ]
    }
  ],
  "rules": [
    "Regex MST chuẩn: /^\\d{10}(-\\d{3})?$/ (sau khi trim khoảng trắng).",
    "Công thức Check Digit N10: weights = [31, 29, 23, 19, 17, 13, 7, 5, 3]; sum = sum(d[i] * weights[i] for i=0..8); expected_d9 = 10 - (sum % 11). Hợp lệ khi expected_d9 === d[9] (và d[9] thuộc 0..9).",
    "Chi nhánh/đơn vị phụ thuộc (13 số) kế thừa 10 chữ số đầu của doanh nghiệp mẹ, nên phải pass kiểm tra N10 trên 10 số đầu."
  ],
  "pitfalls": [
    "Chỉ kiểm tra độ dài 10 hoặc 13 số bằng Regex mà không kiểm tra Check Digit N10, cho phép nhập số bừa bãi như '0000000000' hoặc '1234567890'.",
    "Chặn cứng người dùng không cho đặt hàng hoặc lưu thông tin khi API tra cứu MST bên thứ ba bị timeout/rate-limit.",
    "Cache vĩnh viễn thông tin MST mà không có TTL hoặc nút làm mới, dẫn đến xuất hóa đơn theo địa chỉ cũ khi khách hàng vừa chuyển trụ sở."
  ],
  "checklist": [
    "Hàm validateVietnameseTaxCode(mst) kiểm tra cả Regex 10/13 số và thuật toán Check Digit N10.",
    "Service tra cứu MST có Redis cache (TTL hợp lý) và fallback nhập tay khi API ngoài gián đoạn.",
    "Bộ unit test với các MST thật hợp lệ (10 số, 13 số) và các MST sai chữ số kiểm tra.",
    "Giao diện hiển thị cảnh báo nếu MST đang ở trạng thái ngừng hoạt động."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
