import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
