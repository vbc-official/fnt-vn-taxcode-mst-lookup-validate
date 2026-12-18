#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="411"
SKILL_SLUG="fnt-vn-taxcode-mst-lookup-validate"
REPO_URL="https://github.com/vbc-official/fnt-vn-taxcode-mst-lookup-validate.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Chuỗi Mã số thuế đầu vào" "Chuỗi MST người dùng nhập (có thể chứa khoảng trắng hoặc dấu gạch ngang ở định dạng 10-3)."
  printf '  - %s: %s\n' "Nguồn API tra cứu thông tin" "Endpoint tra cứu MST uy tín (ví dụ api.vietqr.io/v2/business/{taxCode} hoặc API nội bộ/nhà cung cấp HĐĐT)."
  printf '  - %s: %s\n' "Chính sách Cache & Rate Limit" "Thời gian lưu cache kết quả tra cứu (thường 7-30 ngày cho thông tin tên/địa chỉ) và giới hạn gọi API."
  printf '  - %s: %s\n' "Chính sách xử lý MST chi nhánh" "Cách xử lý khi người dùng nhập MST 13 số dạng 0101234567-001 hoặc 0101234567001."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Hàm validateVietnameseTaxCode(mst) kiểm tra cả Regex 10/13 số và thuật toán Check Digit N10."
  printf '%s\n' "2. [ ] Service tra cứu MST có Redis cache (TTL hợp lý) và fallback nhập tay khi API ngoài gián đoạn."
  printf '%s\n' "3. [ ] Bộ unit test với các MST thật hợp lệ (10 số, 13 số) và các MST sai chữ số kiểm tra."
  printf '%s\n' "4. [ ] Giao diện hiển thị cảnh báo nếu MST đang ở trạng thái ngừng hoạt động."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
