import io, zipfile, requests, re, json
from collections import Counter
from backend.config import GITHUB_TOKEN

SKIP={"node_modules",".git","venv",".venv","dist","build","__pycache__"}
def inspect_repo(repo_url):
    m=re.match(r"https?://github\.com/([^/]+)/([^/#?]+)", repo_url.strip())
    if not m: raise ValueError("Enter a valid public GitHub repository URL.")
    owner, repo=m.group(1),m.group(2).removesuffix(".git")
    headers={"Accept":"application/vnd.github+json"}
    if GITHUB_TOKEN: headers["Authorization"]=f"Bearer {GITHUB_TOKEN}"
    meta=requests.get(f"https://api.github.com/repos/{owner}/{repo}",headers=headers,timeout=20)
    meta.raise_for_status(); info=meta.json()
    branch=info.get("default_branch") or "main"
    z=requests.get(f"https://api.github.com/repos/{owner}/{repo}/zipball/{branch}",headers=headers,timeout=45)
    z.raise_for_status()
    counts=Counter(); files=[]; total=0; readme=False; has_tests=False; has_license=bool(info.get("license"))
    extmap={".py":"Python",".js":"JavaScript",".ts":"TypeScript",".tsx":"TypeScript/React",".jsx":"JavaScript/React",".java":"Java",".cpp":"C++",".c":"C",".html":"HTML",".css":"CSS",".sql":"SQL"}
    with zipfile.ZipFile(io.BytesIO(z.content)) as arc:
        for item in arc.infolist():
            if item.is_dir(): continue
            parts=item.filename.split("/")
            if any(p in SKIP for p in parts): continue
            name=parts[-1].lower()
            if name in ("readme.md","readme.txt"): readme=True
            if "test" in name or "spec" in name: has_tests=True
            ext="."+name.rsplit(".",1)[-1] if "." in name else ""
            if ext in extmap:
                counts[extmap[ext]]+=1; total+=1
                if len(files)<80: files.append(item.filename)
    languages=dict(counts)
    score= min(100, round(20 + min(total,30)*1.2 + (15 if readme else 0) + (10 if has_tests else 0) + (5 if has_license else 0),1))
    strengths=[]
    if readme: strengths.append("Repository includes a README.")
    if has_tests: strengths.append("Test-related files are present.")
    if languages: strengths.append("Multiple source files were detected: "+", ".join(languages))
    gaps=[]
    if not readme: gaps.append("Add a clear README with problem, setup, features, screenshots and usage.")
    if not has_tests: gaps.append("Add unit or integration tests for important functionality.")
    if not has_license: gaps.append("Consider adding a suitable open-source license if you intend to publish the project.")
    if total<8: gaps.append("Expand implementation depth and organise the code into clear modules.")
    report={"repository":info.get("full_name"),"description":info.get("description"),"stars":info.get("stargazers_count",0),
      "default_branch":branch,"languages_detected":languages,"source_file_count":total,"sample_files":files,
      "readme_found":readme,"tests_detected":has_tests,"license_found":has_license,"score":score,
      "strengths":strengths or ["Repository was accessed successfully."],"improvement_plan":gaps,
      "limitations":["This is static repository inspection, not a full execution or security audit.",
                     "Repository structure alone cannot prove individual student authorship."]}
    return report
