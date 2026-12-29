import os,platform,subprocess,json,shutil,glob
from pathlib import Path
def cmd(c):return subprocess.getoutput(c)
cg={k:Path('/sys/fs/cgroup/'+k).read_text().strip() for k in ['cpu.max','cpuset.cpus.effective','memory.max','memory.swap.max','memory.current','memory.peak','pids.max']}
env=dict(os=platform.freedesktop_os_release()['PRETTY_NAME'],kernel=platform.release(),arch=platform.machine(),cpu=cmd("grep -m1 'model name' /proc/cpuinfo"),affinity=sorted(os.sched_getaffinity(0)),logical=os.cpu_count(),ram=cmd('head -1 /proc/meminfo'),cgroup=cg,disk=shutil.disk_usage('.')._asdict(),gpu=glob.glob('/dev/dri/*')+glob.glob('/dev/nvidia*'),graphics=Path('graphics.log').read_text(),install_kib=cmd("dpkg-query -W -f='${Package} ${Installed-Size}\\n' blender blender-data; du -sk profile"))
versions=dict(python=platform.python_version(),blender=cmd('dpkg-query -W blender blender-data'),bpy_python=cmd('head -1 author.log'),ffmpeg=cmd('ffmpeg -version | head -1'),ffprobe=cmd('ffprobe -version | head -1'),extensions=cmd("grep -E '^(id|version|blender_version)' extensions.log"))
for name,data in [('environment',env),('versions',versions)]:
 Path(name+'.json').write_text(json.dumps(data,indent=2))
 print(data)
