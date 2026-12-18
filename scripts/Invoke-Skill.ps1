<#
.SYNOPSIS
PowerShell runner for standalone skill repository fnt-vn-taxcode-mst-lookup-validate.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/fnt-vn-taxcode-mst-lookup-validate'
)

$ErrorActionPreference = 'Stop'
$SkillId = '411'
$SkillSlug = 'fnt-vn-taxcode-mst-lookup-validate'
$RepoUrl = 'https://github.com/vbc-official/fnt-vn-taxcode-mst-lookup-validate.git'

$RequiredInputs = @(
    @{ Field = 'Chuỗi Mã số thuế đầu vào'; Detail = 'Chuỗi MST người dùng nhập (có thể chứa khoảng trắng hoặc dấu gạch ngang ở định dạng 10-3).' },
    @{ Field = 'Nguồn API tra cứu thông tin'; Detail = 'Endpoint tra cứu MST uy tín (ví dụ api.vietqr.io/v2/business/{taxCode} hoặc API nội bộ/nhà cung cấp HĐĐT).' },
    @{ Field = 'Chính sách Cache & Rate Limit'; Detail = 'Thời gian lưu cache kết quả tra cứu (thường 7-30 ngày cho thông tin tên/địa chỉ) và giới hạn gọi API.' },
    @{ Field = 'Chính sách xử lý MST chi nhánh'; Detail = 'Cách xử lý khi người dùng nhập MST 13 số dạng 0101234567-001 hoặc 0101234567001.' }
)
$Checklist = @(
    'Hàm validateVietnameseTaxCode(mst) kiểm tra cả Regex 10/13 số và thuật toán Check Digit N10.',
    'Service tra cứu MST có Redis cache (TTL hợp lý) và fallback nhập tay khi API ngoài gián đoạn.',
    'Bộ unit test với các MST thật hợp lệ (10 số, 13 số) và các MST sai chữ số kiểm tra.',
    'Giao diện hiển thị cảnh báo nếu MST đang ở trạng thái ngừng hoạt động.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Kiểm tra định dạng và tra cứu thông tin Mã số thuế doanh nghiệp tự động'
            Category = 'Tích hợp Web/App & Fintech Việt Nam'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
