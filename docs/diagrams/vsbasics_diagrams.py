"""Draw the diagrams of docs/cloud/VSPHERE(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/vsbasics_diagrams.py

Kept apart from build.py so the two can be edited at the same time. Writes vb-*.svg and vb-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import EDGE, T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# Step 1 — a host cut into VMs
# =====================================================================================================================

d = diagram("vb-01-vm-host", 1000, 400, T("One physical server, cut into VMs by the hypervisor",
                                          "一台物理服务器，被 hypervisor 切成几台虚拟机"))
d.lane(16, 14, 968, 330, T("ONE PHYSICAL SERVER  ·  A HOST", "一台物理服务器 · 一台主机"))
d.row(56, 80, 40, 25, [
    ("vm1", 290, "infra", T("VM pfsense", "虚拟机 pfsense"), T("pfSense\nits own kernel", "pfSense\n自己的内核")),
    ("vm2", 290, "env", T("VM applab", "虚拟机 applab"), T("Ubuntu\nits own kernel", "Ubuntu\n自己的内核")),
    ("vm3", 290, "env", T("VM app-staging", "虚拟机 app-staging"), T("Ubuntu\nits own kernel", "Ubuntu\n自己的内核")),
])
d.node("hyp", 40, 190, 920, 56, "app", T("ESXi, the hypervisor", "ESXi，hypervisor"),
       T("shares the hardware between the VMs, keeps them apart", "在虚拟机之间分配硬件，并把它们隔开"))
d.node("hw", 40, 272, 920, 56, "store", T("the hardware", "硬件"),
       T("CPUs · memory · disks · network cards", "CPU · 内存 · 磁盘 · 网卡"))
for vm, f in (("vm1", 0.1576), ("vm2", 0.5), ("vm3", 0.8424)):
    d.edge(vm, "hyp", "b", ("t", f), step=1)
d.edge("hyp", "hw", "b", "t", step=2)
d.note(20, 372, T("A container shares its host's kernel; a VM boots its own. In the lab, the VMs run Docker, and Docker runs the containers.",
                  "容器和主机共用内核；虚拟机引导自己的内核。在实验环境里，虚拟机运行 Docker，Docker 运行容器。"), italic=True)


# =====================================================================================================================
# Step 2 — everything goes through vCenter
# =====================================================================================================================

d = diagram("vb-02-who-is-who", 1000, 380, T("You, Terraform and govc all talk to vCenter, never to the hosts",
                                             "你、Terraform 和 govc 都只和 vCenter 对话，从不直接找主机"))
d.node("you", 20, 40, 200, 64, "person", T("you", "你"), T("a browser", "浏览器"))
d.node("tf", 20, 148, 200, 64, "deploy", "Terraform", "vmware/vsphere")
d.node("govc", 20, 260, 200, 64, "app", "govc", T("a terminal", "终端"))
d.node("client", 280, 40, 200, 64, "app", "vSphere Client", "vcenter…/ui")
d.node("vc", 540, 130, 190, 100, "infra", "vCenter Server",
       T("one login · clusters\ntemplates · permissions", "一次登录 · 集群\n模板 · 权限"))
d.node("h1", 790, 40, 190, 64, "env", T("ESXi host 1", "ESXi 主机 1"), T("esx01 · its VMs", "esx01 · 它的虚拟机"))
d.node("h2", 790, 148, 190, 64, "env", T("ESXi host 2", "ESXi 主机 2"), T("esx02 · its VMs", "esx02 · 它的虚拟机"))
d.node("h3", 790, 260, 190, 64, "env", T("ESXi host 3", "ESXi 主机 3"), T("esx03 · its VMs", "esx03 · 它的虚拟机"))
d.edge("you", "client", step=1)
d.edge("client", "vc", "r", ("l", 0.3), via=[(510, None), (None, 160)], step=2)
d.edge("tf", "vc", "r", ("l", 0.5), label=T("API, HTTPS", "API，HTTPS"), label_at=(380, 172), step=2)
d.edge("govc", "vc", "r", ("l", 0.7), via=[(510, None), (None, 200)], step=2)
d.edge("vc", "h1", ("r", 0.2), "l", via=[(760, None), (None, 72)], step=3)
d.edge("vc", "h2", ("r", 0.5), "l", step=3)
d.edge("vc", "h3", ("r", 0.8), "l", via=[(760, None), (None, 292)], step=3)
d.note(20, 360, T("One address, one user, whatever the number of hosts: you log in to vCenter, never to a host.",
                  "一个地址、一个用户，不管有多少台主机：你登录的是 vCenter，从不登录主机。"), italic=True)


# =====================================================================================================================
# Step 3 — the inventory
# =====================================================================================================================

d = diagram("vb-03-inventory", 1000, 430, T("Where a VM lives in the vSphere inventory, and the names Terraform asks for",
                                            "虚拟机在 vSphere 清单中的位置，以及 Terraform 要的名字"))
d.node("dc", 20, 40, 200, 64, "infra", "Datacenter1", "VSPHERE_DATACENTER")
d.node("cl", 20, 170, 200, 64, "infra", "Cluster1", "VSPHERE_CLUSTER")
d.node("hosts", 280, 40, 210, 64, "env", T("hosts (ESXi)", "主机（ESXi）"), "esx01 · esx02 · esx03")
d.node("pool", 280, 170, 210, 64, "app", T("resource pool", "资源池"), "Cluster1/Resources")
d.node("vms", 560, 170, 200, 64, "env", T("VMs", "虚拟机"), "pfsense · applab · …")
d.node("ds", 560, 40, 200, 64, "store", T("datastore", "数据存储"), "VSPHERE_DATASTORE")
d.node("net", 790, 40, 190, 64, "app", T("port group", "端口组"), "VSPHERE_NETWORK")
d.node("folder", 560, 300, 200, 64, "infra", T("folder devops", "文件夹 devops"), T("only sorts them", "只用来整理"))
d.node("tpl", 790, 300, 190, 64, "deploy", T("template", "模板"), "ubuntu-24.04-cloud")
d.edge("dc", "cl", "b", "t", step=1)
d.edge("cl", "hosts", ("r", 0.25), "l", via=[(250, None), (None, 72)], step=2)
d.edge("cl", "pool", ("r", 0.5), "l", step=2)
d.edge("pool", "vms", step=3)
d.edge("vms", "ds", "t", "b", color="green", dashed=True, label=T("disks", "磁盘"), label_at=(672, 140), step=4)
d.edge("vms", "net", "r", "b", via=[(885, None)], color="green", dashed=True,
       label=T("network cards", "网卡"), label_at=(822, 194), step=4)
d.edge("vms", "folder", "b", "t", dashed=True, label=T("sorted in", "放在"), label_at=(672, 270), step=4)
d.edge("folder", "tpl", step=5)
d.note(20, 296, T("Four views show this tree:", "四个视图展示这棵树："), bold=True, color="#333")
d.note(20, 318, "Hosts and Clusters · VMs and Templates", italic=True)
d.note(20, 338, "Storage · Networking", italic=True)
d.note(20, 410, T("Terraform looks each name up letter by letter: copy them exactly, capitals and spaces included.",
                  "Terraform 逐个字母地查找每个名字：原样复制，大小写和空格都不能错。"), italic=True, bold=True,
       color="#D0342C")


# =====================================================================================================================
# Step 5 — the lab's network
# =====================================================================================================================

d = diagram("vb-04-network", 1000, 430, T("The lab's two port groups: pfSense is the only door to the private VLAN",
                                          "实验环境的两个端口组：pfSense 是通往私有 VLAN 的唯一入口"))
d.node("inet", 40, 30, 220, 64, "person", T("the internet", "互联网"), "203.0.113.0/28")
d.node("vmnet", 40, 150, 220, 64, "app", T("port group VMNetwork", "端口组 VMNetwork"), T("public addresses", "公网地址"))
d.node("pf", 340, 150, 220, 150, "infra", T("VM pfsense", "虚拟机 pfsense"),
       T("WAN 203.0.113.4\nLAN 10.10.0.1\nthe only door", "WAN 203.0.113.4\nLAN 10.10.0.1\n唯一的入口"))
d.node("vlan", 640, 150, 320, 64, "app", T("port group VLAN10", "端口组 VLAN10"), T("private · 10.10.0.0/24", "私有 · 10.10.0.0/24"))
d.node("applab", 640, 300, 150, 64, "env", "VM applab", "10.10.0.10")
d.node("stg", 810, 300, 150, 64, "env", "VM app-staging", "10.10.0.20")
d.edge("inet", "vmnet", "b", "t", label=T("uplinks", "上行链路"), label_at=(196, 128), step=1)
d.edge("vmnet", "pf", "r", ("l", 0.2133), label=T("vNIC WAN", "vNIC WAN"), label_at=(300, 172), step=2)
d.edge("pf", "vlan", ("r", 0.2133), "l", label=T("vNIC LAN", "vNIC LAN"), label_at=(600, 172), step=3)
d.edge("vlan", "applab", ("b", 0.2344), "t", step=4)
d.edge("vlan", "stg", ("b", 0.7656), "t", step=4)
d.note(40, 260, T("No card on VMNetwork:", "在 VMNetwork 上没有网卡："), bold=True, color="#333")
d.note(40, 280, T("applab and app-staging go out", "applab 和 app-staging"), italic=True)
d.note(40, 298, T("only through pfSense.", "只能经过 pfSense 出去。"), italic=True)
d.note(20, 398, T("A port group is a cable, not a DHCP server: the address is set inside the VM, by the installer or cloud-init.",
                  "端口组是一根网线，不是 DHCP 服务器：地址在虚拟机内部设置，由安装程序或 cloud-init 设置。"), italic=True)
d.note(20, 420, T("Two VLANs talk only through a router: here, pfSense.", "两个 VLAN 只能通过路由器通信：在这里就是 pfSense。"),
       italic=True, bold=True, color="#2F6FDB")


# =====================================================================================================================
# Step 7 — the life of a VM
# =====================================================================================================================

d = diagram("vb-05-vm-life", 1000, 340, T("The life of a VM: created, running, changed, shut down, deleted",
                                          "虚拟机的一生：创建、运行、修改、关机、删除"))
d.node("new", 20, 40, 210, 80, "person", "New Virtual Machine", T("+ the Ubuntu ISO\ninstalled by hand", "+ Ubuntu ISO\n手动安装"))
d.node("clone", 20, 170, 210, 80, "deploy", T("clone a template", "克隆模板"), T("ubuntu-24.04-cloud\nby Terraform", "ubuntu-24.04-cloud\n由 Terraform"))
d.node("run", 290, 105, 200, 80, "env", T("running", "运行中"), T("Power On\nTools report the IP", "Power On\nTools 报告 IP"))
d.node("edit", 550, 40, 200, 80, "app", "Edit Settings", T("CPU, memory: shut down\ndisk: grows, never shrinks", "CPU、内存：先关机\n磁盘：只增不减"))
d.node("snap", 550, 170, 200, 80, "store", T("snapshot", "快照"), T("before a risky change\ndeleted within days", "有风险的修改之前\n几天内删除"))
d.node("off", 800, 40, 180, 80, "infra", "Shut Down Guest OS", T("not Power Off", "不用 Power Off"))
d.node("del", 800, 170, 180, 80, "danger", "Delete from Disk", T("the files are freed\nTerraform: destroy", "文件被释放\nTerraform：destroy"))
d.edge("new", "run", "r", ("l", 0.3), via=[(260, None), (None, 129)], step=1)
d.edge("clone", "run", "r", ("l", 0.7), via=[(260, None), (None, 161)], step=1)
d.edge("run", "edit", ("r", 0.25), "l", via=[(520, None), (None, 80)], step=2)
d.edge("run", "snap", ("r", 0.75), "l", via=[(520, None), (None, 210)], color="green", dashed=True, step=2)
d.edge("edit", "off", step=3)
d.edge("off", "del", "b", "t", color="red", step=4)
d.note(20, 300, T("Remove from Inventory only hides the VM: its files stay on the datastore.",
                  "Remove from Inventory 只是把虚拟机藏起来：它的文件还留在数据存储上。"), italic=True, bold=True,
       color=EDGE["red"])
d.note(20, 322, T("What Terraform made, Terraform deletes: otherwise its state still believes the VM exists.",
                  "Terraform 创建的，由 Terraform 删除：否则它的状态还以为虚拟机存在。"), italic=True)


# =====================================================================================================================
# Step 8 — a snapshot
# =====================================================================================================================

d = diagram("vb-06-snapshot", 1000, 300, T("A snapshot: a delta disk, then revert or delete",
                                           "快照：一个增量磁盘，然后还原或删除"))
d.node("base", 20, 60, 200, 80, "store", "app-staging.vmdk", T("the disk, frozen\nfrom the snapshot on", "磁盘，从快照那一刻\n起不再变化"))
d.node("take", 280, 60, 200, 80, "person", "Take Snapshot", T("just before\na risky change", "就在有风险的\n修改之前"))
d.node("delta", 540, 60, 200, 80, "store", "app-staging-000001.vmdk", T("every new write\ngrows here", "每次新的写入\n都在这里增长"))
d.node("revert", 800, 20, 180, 80, "danger", "Revert", T("delta thrown away:\nback to the snapshot", "丢掉增量：\n回到快照那一刻"))
d.node("merge", 800, 130, 180, 80, "env", T("Delete snapshot", "删除快照"), T("delta merged:\nkeep the present", "合并增量：\n保留现在"))
d.edge("base", "take", step=1)
d.edge("take", "delta", step=2)
d.edge("delta", "revert", ("r", 0.3), "l", via=[(770, None), (None, 60)], label=T("it failed", "失败了"),
       label_at=(712, 46), color="red", step=3)
d.edge("delta", "merge", ("r", 0.7), "l", via=[(770, None), (None, 170)], label=T("it works", "成功了"),
       label_at=(712, 186), color="green", step=3)
d.note(20, 256, T("A snapshot lives on the VM's own datastore: it is not a backup.",
                  "快照放在虚拟机自己的数据存储上：它不是备份。"), italic=True, bold=True, color=EDGE["red"])
d.note(20, 278, T("Left for weeks, the delta grows and slows the VM down: none older than a week.",
                  "放上几个星期，增量会越长越大并拖慢虚拟机：不要留超过一周的。"), italic=True)


# =====================================================================================================================
# Step 9 — what a cluster does
# =====================================================================================================================

d = diagram("vb-07-cluster", 1000, 400, T("A cluster: HA restarts the VMs of a dead host, vMotion moves running ones",
                                          "集群：HA 重启宕机主机上的虚拟机，vMotion 移动运行中的虚拟机"))
d.lane(16, 14, 968, 300, T("CLUSTER1  ·  DRS CHOOSES THE HOST OF EACH VM", "CLUSTER1 · DRS 为每台虚拟机选择主机"))
d.node("h1", 40, 56, 280, 64, "danger", "esx01", T("fails at night", "半夜宕机"))
d.node("h2", 360, 56, 280, 64, "env", "esx02", T("healthy", "正常"))
d.node("h3", 680, 56, 280, 64, "env", "esx03", T("healthy", "正常"))
d.node("a", 40, 210, 280, 64, "skip", T("app-staging on esx01", "esx01 上的 app-staging"), T("stopped with its host", "随主机一起停了"))
d.node("b", 360, 210, 280, 64, "env", T("app-staging on esx02", "esx02 上的 app-staging"), T("restarted: it boots again", "被重启：重新引导"))
d.node("c", 680, 210, 280, 64, "env", T("applab on esx03", "esx03 上的 applab"), T("moved, never stopped", "被移动，从未停止"))
d.edge("h1", "a", "b", "t", color="red", dashed=True, step=1)
d.edge("a", "b", label="HA", label_at=(340, 232), color="red", step=2)
d.edge("h2", "h3", label="vMotion", label_at=(660, 46), color="purple", step=3)
d.edge("h3", "c", "b", "t", color="purple", step=4)
d.note(20, 350, T("HA restarts a VM, it does not keep it running: its services must start alone at boot.",
                  "HA 是重启虚拟机，不是让它一直运行：里面的服务必须在开机时自己启动。"), italic=True, bold=True,
       color=EDGE["red"])
d.note(20, 374, T("That is why Terraform and the guides name a cluster and a resource pool, never a host.",
                  "所以 Terraform 和各篇指南写的是集群和资源池，从不写主机。"), italic=True)


# =====================================================================================================================
# Step 13 — a click, and the same in Terraform
# =====================================================================================================================

d = diagram("vb-08-click-terraform", 1000, 410, T("Each click of the wizard, and the line of Terraform that does it",
                                                  "向导里的每一次点击，以及做同一件事的那行 Terraform"))
d.note(20, 36, T("In the vSphere Client", "在 vSphere Client 里"), bold=True, color="#333")
d.note(580, 36, "terraform/modules/instance/main.tf", bold=True, color="#333")
rows = [
    (T("datacenter · cluster · resource pool", "数据中心 · 集群 · 资源池"), 'data "vsphere_resource_pool"'),
    (T("datastore · port group", "数据存储 · 端口组"), 'data "vsphere_datastore" · "vsphere_network"'),
    ("New VM from This Template", "clone { template_uuid = … }"),
    (T("name · CPU · memory", "名字 · CPU · 内存"), "name · num_cpus · memory"),
    (T("disk size · Thin Provision", "磁盘大小 · Thin Provision"), "disk { thin_provisioned = true }"),
    ("Delete from Disk", "terraform destroy"),
]
for i, (click, code) in enumerate(rows):
    y = 50 + i * 52
    d.node(f"c{i}", 20, y, 400, 40, "person", click)
    d.node(f"t{i}", 580, y, 400, 40, "deploy", code)
    d.edge(f"c{i}", f"t{i}", step=i + 1)
d.note(20, 388, T("The click is done once and forgotten; the file is in git, reviewed, and gives the same VM every time.",
                  "点击做一次就被忘了；文件在 git 里，经过审阅，每次都给出同样的虚拟机。"), italic=True)


if __name__ == "__main__":
    build.main()
