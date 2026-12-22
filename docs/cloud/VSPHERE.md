# VMware vSphere for beginners: from one server to the lab's VMs

**English** · [中文](VSPHERE.zh.md) · Cheatsheet: [VSPHERE-CHEATSHEET.md](VSPHERE-CHEATSHEET.md) · Next: [A company GitLab on VMware vSphere](GITLAB-VSPHERE.md) · [The lab's sites on vSphere](CLOUD.md)

The guides of this folder create VMs on **VMware vSphere**: two for [a company GitLab](GITLAB-VSPHERE.md), then
`pfsense`, `applab`, `app-staging` and `app-demo` for [the lab's sites](CLOUD.md). They use words like *datastore*,
*port group*, *template* and *vCenter* as if you already knew them. This page explains them from zero. You learn
what a virtual machine is, what VMware, vSphere, ESXi and vCenter are, how the vSphere Client is organised, and how
a VM lives: created, started, snapshotted, cloned, deleted. Then you see where each of these words appears in the
lab.

You need no VMware background: only a browser, and, for Steps 11 and 12, a vSphere user that may create a VM. You
can read Steps 1 to 10 without any vSphere at all.

| Step | You learn | You do |
| --- | --- | --- |
| 1 | what a virtual machine is, and what a hypervisor does | read |
| 2 | VMware, vSphere, ESXi, vCenter: who is who | read |
| 3 | the inventory: datacenter, cluster, host, resource pool, folder | read |
| 4 | storage: datastores and the files of a VM | read |
| 5 | network: virtual switches, port groups, VLANs | read |
| 6 | a tour of the vSphere Client | look around, change nothing |
| 7 | the life of a VM: create, power, VMware Tools, delete | read |
| 8 | snapshots, clones, templates and OVA files | read |
| 9 | what a cluster does for you: vMotion, HA, DRS | read |
| 10 | users, roles and permissions | read |
| 11 | your first VM, made and deleted safely | practise |
| 12 | the command line: `govc` | optional |
| 13 | how the lab uses all of this | read, with the other guides open |
| 14 | the mistakes every beginner makes, and the words | keep it for later |
| 15 | everything on one page | the [cheatsheet](VSPHERE-CHEATSHEET.md) |

**How to read this page.** The pictures move: dots travel along the arrows and replay the story, in the colours of the
tutorial (yellow: you, grey: servers and vCenter, blue: vSphere objects, green: something running or stored, purple:
Terraform, red: danger). The lab cannot show your vSphere, so this page has no screenshots: a **📍 path** names each
view and menu as it is written on screen (vSphere 8; older versions put a few menus elsewhere). Each step ends with a
**cheatsheet** box; Step 15 and the [cheatsheet page](VSPHERE-CHEATSHEET.md) gather them.

---

## Step 1 — What a virtual machine is

A **physical server** is a box: processors, memory, disks, network cards. Install one operating system on it and the
whole box belongs to that system, even when it uses a tenth of it.

A **virtual machine** (VM) is a computer made of software. A program called a **hypervisor** runs on the physical
server and cuts it into several VMs. Each VM believes it has its own processors, memory, disk and network card; each
runs its own operating system (Ubuntu, Windows, pfSense), started and stopped on its own. The hypervisor shares the
real hardware between them and keeps them apart: a VM cannot read another VM's memory or disk.

![One physical server, cut into VMs by the hypervisor](../diagrams/vb-01-vm-host.svg)

**Two kinds of hypervisor.** A *type 2* hypervisor is a program on your PC, next to your other programs: VirtualBox,
VMware Workstation, Hyper-V on Windows. A *type 1* hypervisor *is* the operating system of the server: it runs
nothing else but VMs. Servers use type 1, because nothing sits between the VMs and the hardware. **ESXi**, the
hypervisor of vSphere, is type 1.

**A VM is not a container.** The lab on your PC runs GitLab and the sites in Docker **containers**
([the lab's engine](../local/COMPOSE.md)). A container shares the kernel of its host: it starts in a second, but it is
always Linux on Linux. A VM has its own kernel and its own virtual hardware: it starts like a real computer, in a
minute, and can run any system. The two work together: in the lab's sites, VMs on vSphere run Docker, and Docker runs
the containers.

| | A container (the lab on your PC) | A VM (the lab on vSphere) |
| --- | --- | --- |
| Shares with its host | the kernel | only the hardware, through the hypervisor |
| Starts in | about a second | about a minute: it boots |
| Runs | Linux programs | any operating system |
| Made from | an image (`gitlab/gitlab-ce`) | an ISO to install, or a template to clone |
| Size | megabytes | gigabytes |

> **Cheatsheet — step 1**
> - 🖥️ **VM:** a computer made of software, with its own system, on a shared physical server
> - 🧱 **Hypervisor:** the program that cuts the server into VMs; ESXi is a *type 1* (it is the server's system)
> - 🐳 **Container ≠ VM:** a container shares the kernel; a VM boots its own
> - ✅ **Remember:** in the lab, VMs run Docker, and Docker runs the containers

---

## Step 2 — VMware, vSphere, ESXi, vCenter: who is who

Four names come back on every page. They are not four products to choose between: they fit together.

| Name | What it is | Where you meet it |
| --- | --- | --- |
| **VMware** | the company (part of Broadcom since 2023) | the logo, the licences |
| **vSphere** | the whole platform for VMs: ESXi + vCenter | "VMware vSphere", the name of the guides |
| **ESXi** | the hypervisor, installed on each physical server; such a server is called a **host** | the hosts in the tree, `esx01.example.com` |
| **vCenter Server** | the server that manages many hosts together: one place, one login, the clusters, the templates, the permissions | `https://vcenter.example.com` |
| **vSphere Client** | the web page of vCenter, where you click | `https://vcenter.example.com/ui` |

![You, Terraform and govc all talk to vCenter, never to the hosts](../diagrams/vb-02-who-is-who.svg)

Everything goes through **vCenter**: your clicks, Terraform's requests (the provider `vmware/vsphere`, see
[Terraform for beginners](TERRAFORM.md)) and the commands of `govc` (Step 12). You never log in to the hosts
themselves. That is why the guides ask for "the vCenter address" and "a vSphere user": one address, one account,
whatever the number of servers behind it.

**Who runs it.** Someone installed ESXi on the hosts and vCenter on top. That is either a **hosting provider** (you
rent "a vSphere of your own" on their servers) or **your IT team** (the servers are the company's). In both cases you
receive the same things: an address, a user, and a share of the resources. The guides of this folder work the same
on both.

> **Cheatsheet — step 2**
> - 🏢 **VMware** = the company · **vSphere** = the platform · **ESXi** = the hypervisor on each host · **vCenter** = the manager of all hosts
> - 🌐 **vSphere Client** = vCenter's web page, `https://vcenter.example.com/ui`
> - 🔌 **Everything goes through vCenter:** your clicks, Terraform, `govc`
> - ✅ **Remember:** you log in to vCenter, never to the hosts

---

## Step 3 — The inventory: where a VM lives

vCenter shows everything it manages as a tree, the **inventory**. Each VM has its place in it, and the names of
this tree are the ones Terraform asks for ([The lab's sites, Step 6](CLOUD.md#step-6--what-terraform-needs-a-vsphere-user-and-seven-names)).

```
vcenter.example.com                      vCenter itself
└── Datacenter1                          a datacenter: a container for everything below
    └── Cluster1                         a cluster: hosts that share their power
        ├── esx01.example.com            a host (ESXi)
        ├── esx02.example.com
        ├── Resources                    the cluster's resource pool (the root one)
        │   └── lab                      a resource pool of your own (optional)
        │       └── apps                 a pool inside it, for the VMs Terraform makes
        ├── pfsense                      a VM
        ├── applab
        └── app-staging
```

| Object | In plain words | In the lab |
| --- | --- | --- |
| **Datacenter** | the top folder of everything: hosts, VMs, storage, networks. Not a building | `VSPHERE_DATACENTER` |
| **Cluster** | a group of hosts managed as one big computer (Step 9) | `VSPHERE_CLUSTER`, usually `Cluster1` |
| **Host** | one physical server with ESXi | you rarely choose one: the cluster does |
| **Resource pool** | a share of the cluster's CPU and memory, with limits if you want; every cluster has a hidden root pool, `Resources` | `VSPHERE_RESOURCE_POOL`, `Cluster1/Resources/lab/apps` |
| **Folder** | a folder to sort VMs and templates; it changes nothing to how they run, but a permission given on it covers what is inside | `VSPHERE_FOLDER`, `devops/apps` |
| **VM** | a virtual machine | `applab`, `app-staging` |
| **Template** | a VM frozen as a model, that cannot be started, only cloned (Step 8) | `ubuntu-24.04-cloud` |

The same objects appear in four **views** of the vSphere Client, each one showing the tree from another side
(Step 6). A VM is in **Hosts and Clusters** (where it runs), in **VMs and Templates** (in which folder it is sorted),
and its disk is in **Storage**, its network card in **Networking**.

![Where a VM lives in the inventory, and the names Terraform asks for](../diagrams/vb-03-inventory.svg)

> **Cheatsheet — step 3**
> - 🌳 **Inventory:** vCenter › datacenter › cluster › hosts, resource pools, VMs
> - 📦 **Resource pool:** a share of the cluster; the root one is `<cluster>/Resources`
> - 📁 **Folder:** only for sorting
> - ✅ **Remember:** copy each name exactly, capitals and spaces included: Terraform looks them up letter by letter

---

## Step 4 — Storage: datastores and the files of a VM

A VM's disk is a **file**. That file lives on a **datastore**: a storage space that the hosts share. vSphere does not
care what is behind it: disks inside the hosts (vSAN), a storage array reached over the network (VMFS on iSCSI or
Fibre Channel), or an NFS share. For you, a datastore is a name, a capacity and a free space, shown in
📍 **Storage**.

A VM `app-staging` is a folder of the same name on the datastore:

| File | What it holds |
| --- | --- |
| `app-staging.vmx` | the VM's settings: CPU, memory, devices. A text file |
| `app-staging.vmdk` + `app-staging-flat.vmdk` | the virtual disk: a small descriptor, and the data |
| `app-staging-000001.vmdk` | a **delta disk**, created by a snapshot (Step 8) |
| `app-staging.nvram` | the VM's firmware settings (BIOS or EFI) |
| `vmware.log` | the log of the last starts: read it when a VM refuses to start |

You can see these files in 📍 **Storage › your datastore › Files**, and upload files there (the Ubuntu ISO, in
[the GitLab guide, Step 4](GITLAB-VSPHERE.md#step-4--put-the-ubuntu-iso-on-a-datastore)). Never move or delete a VM's
files from there: use the VM's own menus.

**Thin or thick.** When you create a disk of 40 GB, vSphere can reserve the 40 GB at once (**thick**), or take only
the space really written and grow it later (**thin**). The guides choose thin: a new Ubuntu writes about 3 GB, not 40.
The risk of thin is that the datastore fills up when all the disks grow at the same time: watch its free space.

| Provisioning | Takes on the datastore | When |
| --- | --- | --- |
| **Thin** | only what is written | the lab, and most VMs |
| **Thick lazy zeroed** | everything, at once | when the space must be guaranteed |
| **Thick eager zeroed** | everything, written with zeros first | some databases and clusters ask for it |

> **Cheatsheet — step 4**
> - 💾 **Datastore:** shared storage where VM files and ISO files live
> - 📄 **A VM = a folder:** `.vmx` settings, `.vmdk` disks, `vmware.log`
> - 🪶 **Thin provision:** takes only what is written; watch the datastore's free space
> - ✅ **Remember:** never delete a VM's files by hand; delete the VM

---

## Step 5 — Network: virtual switches, port groups, VLANs

Each VM has one or more **virtual network cards** (vNIC). Each card is plugged into a **port group**, and that choice
decides what the VM can reach. That is the whole of what you choose on the network side.

| Object | In plain words |
| --- | --- |
| **vNIC** | the VM's network card. Choose **VMXNET3** for Linux: the fastest, and Ubuntu knows it |
| **Virtual switch** | a switch made of software inside vSphere. A **distributed switch** spans all the hosts of the cluster, so a VM finds its network on any host |
| **Port group** | a named group of ports on a virtual switch, with the same settings, usually one VLAN. This is the name you choose for a VM: `VMNetwork`, `VLAN10` |
| **VLAN** | a number (1 to 4094) that keeps several networks apart on the same cables. Two port groups on two VLANs cannot talk to each other without a router |
| **Uplink** | a real network card of the host, that links the virtual switch to the physical network |

![The lab's two port groups: pfSense is the only door to the private VLAN](../diagrams/vb-04-network.svg)

That is the lab's design ([The lab's sites, Step 2](CLOUD.md#step-2--the-plan-machines-addresses-names)): only
`pfsense` has a card on `VMNetwork`, the port group that carries the public addresses; every other VM is only on the
private port group `VLAN10`, so pfSense is their only door. Your port groups may have other names: whoever runs your
vSphere tells you which one is public and which ones are private.

vSphere hands out no IP address: a port group is a cable, not a DHCP server. The address is set inside the VM, by the
Ubuntu installer, by cloud-init, or by a DHCP server on that network (pfSense, in the lab, if you turn it on).

> **Cheatsheet — step 5**
> - 🔌 **vNIC → port group:** the only network choice of a VM; VMXNET3 for Linux
> - 🏷️ **Port group = a named network**, usually one VLAN: `VMNetwork` (public), `VLAN10` (private)
> - 🧱 **Two VLANs** talk only through a router: pfSense in the lab
> - ✅ **Remember:** vSphere gives no address: the VM, cloud-init or a DHCP server does

---

## Step 6 — A tour of the vSphere Client

Open `https://vcenter.example.com/ui` and log in ([the GitLab guide, Step 3](GITLAB-VSPHERE.md#step-3--get-into-vsphere)).
Change nothing yet: look.

**The four views**, the four icons above the tree on the left:

| View | Shows | You go there to |
| --- | --- | --- |
| 📍 **Hosts and Clusters** | datacenter › cluster › hosts, resource pools, VMs | create a VM, deploy an OVA, see where a VM runs |
| 📍 **VMs and Templates** | the folders, the VMs, the templates | find a VM or a template, sort them |
| 📍 **Storage** | the datastores | see the free space, upload an ISO |
| 📍 **Networking** | the switches and port groups | read a port group's name, see which VMs are on it |

**The page of a VM.** Click a VM. Its **Summary** tab shows what you check most often:

| Where | What it tells you |
| --- | --- |
| the top line | its power state (▶ on, ■ off), and the buttons **Launch Web Console**, power, **Actions** |
| **Guest OS** | the system, the DNS name and the **IP addresses**, as VMware Tools reports them (Step 7) |
| **VM Hardware** | CPU, memory, disks, network cards and their port group |
| **Notes** | a free text; Terraform writes "Created by Terraform… Do not edit by hand" there |
| **Snapshots** | whether the VM has snapshots (Step 8) |

The other tabs: **Monitor** (graphs of CPU, memory, disk, network; the events of the VM), **Configure**,
**Permissions** (who may do what on it, Step 10).

**The web console.** 📍 **Launch Web Console** opens the VM's screen in a new tab, as if a monitor were plugged into
it. You need it when the network does not work yet: installing Ubuntu, fixing a wrong address, reading a boot
error. Click inside to type; the menu at the top sends **Ctrl+Alt+Delete**.

**Recent Tasks**, at the bottom of the page, lists what you, Terraform and the others asked vCenter to do, with its
result. When a Terraform job fails, look there first: the task named "Clone virtual machine" and its error message.

> **Cheatsheet — step 6**
> - 🧭 **Four views:** Hosts and Clusters · VMs and Templates · Storage · Networking
> - 📋 **VM › Summary:** power, IP address, hardware, notes, snapshots
> - 🖥️ **Launch Web Console:** the VM's screen, when the network is not there yet
> - ✅ **Remember:** Recent Tasks shows every action and its error, Terraform's included

---

## Step 7 — The life of a VM

**Create.** Two ways. **New Virtual Machine** gives an empty computer: you choose the hardware, attach an ISO to its
virtual CD drive, start it and install the system as on a real PC ([the GitLab guide, Steps 5 and 6](GITLAB-VSPHERE.md#step-5--create-the-gitlab-vm)).
**Clone** copies an existing VM or template: the system is already installed (Step 8). The lab installs `applab` by
hand once, and Terraform clones the template for all the others.

**VMware Tools.** A small program inside the VM that talks to vSphere: it reports the VM's IP address to the
**Summary** tab, lets vSphere shut the system down properly, and improves the drivers. On Linux it is the package
**`open-vm-tools`**, already in Ubuntu Server and in the cloud image. Without it, the Summary shows no address, and
Terraform's `wait_for_guest_net_timeout` waits for nothing.

![The life of a VM: created, running, changed, shut down, deleted](../diagrams/vb-05-vm-life.svg)

**Power.** The menu of a VM offers two pairs that look alike and are not:

| Action | What happens | Like on a PC |
| --- | --- | --- |
| **Shut Down Guest OS** | asks the system to stop cleanly (needs VMware Tools) | the menu Shut down |
| **Power Off** | cuts the power at once | pulling the plug |
| **Restart Guest OS** | asks the system to restart cleanly | the menu Restart |
| **Reset** | a hard restart | the reset button |

Use the first of each pair. Keep **Power Off** and **Reset** for a VM that no longer answers: like a pulled plug,
they can lose what was not written to disk yet.

**Change the hardware.** 📍 **Actions › Edit Settings**: CPU, memory, a new disk, a new network card, the ISO of the
CD drive. Adding a disk or making one bigger works while the VM runs; adding CPU or memory usually needs the VM to be
shut down first. A disk can grow, never shrink. After a disk grows, the system inside still has to use the new space
(`growpart` and `resize2fs` on Ubuntu; cloud-init does it alone at the first start).

**Delete.** 📍 **Actions** offers two items, and only one of them frees the space:

| Action | What happens |
| --- | --- |
| **Delete from Disk** | the VM and its files are deleted. Gone for good |
| **Remove from Inventory** | vCenter forgets the VM, but its files stay on the datastore, taking space, invisible in the tree |

The VMs that Terraform made (`app-staging`, `app-demo`) are deleted by Terraform (`terraform destroy`), not by hand:
otherwise its state still believes they exist ([Terraform for beginners, Step 7](TERRAFORM.md#step-7--the-state-terraforms-memory)).

> **Cheatsheet — step 7**
> - ➕ **Create:** New Virtual Machine + an ISO, or a clone of a template
> - 🧰 **VMware Tools** = `open-vm-tools`: the IP address in Summary, clean shutdowns
> - ⏻ **Shut Down Guest OS**, not Power Off · **Restart Guest OS**, not Reset
> - 🗑️ **Delete from Disk** frees the space; Remove from Inventory leaves the files
> - ✅ **Remember:** what Terraform made, Terraform deletes

---

## Step 8 — Snapshots, clones, templates and OVA files

**A snapshot** freezes a VM at one moment: its disks, its settings, and if you want its memory. From then on, every
write goes to a **delta disk** (`-000001.vmdk`), and the original disk no longer changes. **Revert** throws the delta
away and brings the VM back to that moment. **Delete** a snapshot merges the delta into the disk and keeps the
present. 📍 **VM › Actions › Snapshots › Take Snapshot / Manage Snapshots**.

![A snapshot: a delta disk, then revert or delete](../diagrams/vb-06-snapshot.svg)

Take one just before a risky change: an upgrade of GitLab ([the GitLab guide, Step 15](GITLAB-VSPHERE.md#step-15--backups-and-upgrades)),
a new kernel, a change of firewall. Delete it once the change is proven, within a few days.

**A snapshot is not a backup.** It lives on the same datastore as the VM: if the datastore is lost, the snapshot is
lost with it. And a snapshot left for weeks grows its delta disk, slows the VM down, and takes a long time to merge.
Backups are copies kept elsewhere (`gitlab-backup` sent away in the GitLab guide; the nightly dump to S3 in the lab).

| | Snapshot | Backup |
| --- | --- | --- |
| Where | on the VM's datastore | somewhere else: another site, an S3 storage |
| Kept | hours or days | weeks or months |
| Protects against | a failed change | the loss of the VM, of the datastore, of the site |

**A clone** is a full copy of a VM, as a new VM with its own name. It is independent of the original from the start.

**A template** is a VM converted so that it can no longer be started, only cloned (📍 **right-click › Template ›
Convert to Template**). It is the model from which new VMs are made, the same every time. The lab's template
`ubuntu-24.04-cloud` is the Ubuntu **cloud image**: a disk with Ubuntu already installed, which sets itself up at its
first start from a text it is given, through **cloud-init** ([The lab's sites, Step 4](CLOUD.md#step-4--the-vm-applab-and-a-template-for-the-others)).
Never start such a template: it would keep the traces of that start (its machine ID, its logs), and so would every
clone.

**OVF and OVA.** An **OVF** is a VM packed in a standard format (a description plus its disks); an **OVA** is the
same in one file. Vendors ship ready-made VMs that way, Ubuntu among them. 📍 **Deploy OVF Template** turns one into
a VM, which you can then convert to a template; **Export OVF Template** does the opposite.

> **Cheatsheet — step 8**
> - 📸 **Snapshot:** before a risky change; revert if it fails, delete within days if it works
> - 🚫 **Not a backup:** same datastore, short-lived
> - 🧬 **Template:** a VM that can only be cloned; the lab's is `ubuntu-24.04-cloud`, never started
> - 📦 **OVA:** a VM in one file; Deploy OVF Template
> - ✅ **Remember:** an old snapshot slows the VM down: none older than a week

---

## Step 9 — What a cluster does for you: vMotion, HA, DRS

A cluster is several hosts managed as one. Three features make it worth it. Whoever runs your vSphere turns them on;
you only need to know what they do, because they explain things you will see.

![A cluster: HA restarts the VMs of a dead host, vMotion moves running ones](../diagrams/vb-07-cluster.svg)

| Feature | What it does | What you see |
| --- | --- | --- |
| **vMotion** | moves a **running** VM from one host to another, without stopping it | the host of a VM changes in its Summary; nothing else |
| **Storage vMotion** | moves a running VM's disks to another datastore | its datastore changes |
| **HA** (High Availability) | when a host dies, restarts its VMs on the other hosts | a VM rebooted on its own, with an event "vSphere HA restarted this virtual machine" |
| **DRS** (Distributed Resource Scheduler) | chooses the host of each new VM, and uses vMotion to spread the load | you choose a cluster, never a host |
| **Maintenance mode** | empties a host by vMotion before its updates | nothing, if all goes well |

That is why the guides and Terraform name a **cluster** and a **resource pool**, never a host: DRS places the VM.
HA restarts a VM, it does not keep it running: the services inside must start alone at boot
(`systemctl enable`, `restart: unless-stopped` in Docker), as the lab's VMs do.

> **Cheatsheet — step 9**
> - 🚚 **vMotion:** a running VM changes host, without stopping
> - 🚑 **HA:** a host dies, its VMs restart elsewhere
> - ⚖️ **DRS:** vSphere chooses the host
> - ✅ **Remember:** HA restarts the VM: your services must start alone at boot

---

## Step 10 — Users, roles and permissions

vCenter decides who may do what with three pieces:

| Piece | In plain words | Example |
| --- | --- | --- |
| **User** (or group) | who logs in, from vCenter's own directory (`vsphere.local`) or the company's (Active Directory) | `alice@vsphere.local`, `terraform@vsphere.local` |
| **Role** | a named list of rights: power on, clone, change settings, use a datastore… | **Read-only**, **Administrator**, or one made for you |
| **Permission** | a user + a role, given **on one object** of the tree, and usually propagated to everything below it | `terraform` has a role that may clone, on the datacenter |

📍 **Administration › Single Sign On › Users and Groups** creates users; 📍 **Administration › Access Control ›
Roles** creates roles; the **Permissions** tab of an object gives a permission on it. On a hosted vSphere, users often
come from the provider's console instead.

Three rules the guides follow:

- **One user per person**, never a shared one: Recent Tasks and the events then say who did what.
- **One user per program**: Terraform has its own (`terraform@vsphere.local`), its password is a masked CI/CD variable
  (`VSPHERE_PASSWORD`), and nobody logs in with it by hand.
- **Only the rights needed, only where needed**: give the permission on the folder or the resource pool of the lab,
  not on the whole vCenter, when your vSphere is shared with others.

> **Cheatsheet — step 10**
> - 👤 **User + role + object = permission**, propagated downwards
> - 🙋 **One user per person**, 🤖 **one per program** (`terraform`)
> - ✅ **Remember:** the smallest role, on the smallest part of the tree

---

## Step 11 — Your first VM, made and deleted safely

Practise every step of this page on a VM that matters to nobody. You need a vSphere user that may create VMs; on a
vSphere shared with others, ask its administrator first, and use the folder or resource pool they give you.

1. 📍 **Hosts and Clusters › right-click your cluster (or resource pool) › New Virtual Machine**. Name it
   `test-<your name>`. Hardware: 1 CPU, 1 GB, a 10 GB disk, **Thin Provision**; network: a private port group;
   CD/DVD: the Ubuntu ISO from the datastore, **Connect At Power On** ticked.
2. **Power On**, then **Launch Web Console**: the Ubuntu installer starts. You do not need to install it. Look at
   the screen, then close the tab.
3. On the **Summary** tab: the power state, the host it runs on, the datastore. No IP address: there is no system
   and no VMware Tools yet.
4. 📍 **Actions › Snapshots › Take Snapshot**, name `before`. Look at the datastore: a new `-000001.vmdk` appeared in
   the VM's folder.
5. **Power Off** (it is a test: nothing to lose), then 📍 **Edit Settings**: memory 2 GB. **Revert** to `before`
   (📍 **Manage Snapshots**): the memory is 1 GB again.
6. Delete the snapshot, then 📍 **Actions › Delete from Disk**. Check in 📍 **Storage › Files** that the folder
   `test-<your name>` is gone.

You have made, started, watched, snapshotted, changed, reverted and deleted a VM: everything the guides ask you to
do by hand.

> **Cheatsheet — step 11**
> - 🧪 **A test VM:** `test-<you>`, 1 CPU, 1 GB, 10 GB thin, the ISO attached
> - 🔁 **Snapshot → change → revert → delete**, then Delete from Disk
> - ✅ **Remember:** on a shared vSphere, ask first, and stay in your folder

---

## Step 12 — The command line: `govc`

Every click of the vSphere Client is a call of vCenter's API. **`govc`**, a free program from VMware
([github.com/vmware/govmomi](https://github.com/vmware/govmomi/tree/main/govc)), makes those calls from a terminal: handy
to look around quickly, or in a script. It is one executable file, like `terraform`: download it from the project's
releases page, and put it in your `PATH`. Nothing in the lab needs it.

It reads its address and user from the environment. In PowerShell:

```powershell
$env:GOVC_URL      = "vcenter.example.com"
$env:GOVC_USERNAME = "alice@vsphere.local"
$env:GOVC_PASSWORD = Read-Host "vSphere password"     # typed, not stored in the history
$env:GOVC_INSECURE = "1"                              # only if vCenter's certificate is not signed by an authority
```

| Command | What it shows or does |
| --- | --- |
| `govc about` | the version of vCenter: proves the address and the user work |
| `govc ls /` | the datacenters; then `govc ls /Datacenter1/vm`, `/host`, `/datastore`, `/network` |
| `govc find / -type m` | every VM (`-type m`), template included |
| `govc vm.info -r app-staging` | a VM's CPU, memory, power state, IP address, and its resources (`-r`) |
| `govc datastore.info` | the datastores, their capacity and free space |
| `govc vm.power -s app-staging` | Shut Down Guest OS (`-s`); `-on` powers on |
| `govc snapshot.create -vm app-staging before-upgrade` | takes a snapshot |
| `govc snapshot.tree -vm app-staging` | lists its snapshots |

The names the lab's `site.env` asks for are exactly the paths `govc ls` prints: a quick way to copy them without a
typo.

> **Cheatsheet — step 12**
> - ⌨️ **govc:** vCenter's API from a terminal; `GOVC_URL`, `GOVC_USERNAME`, `GOVC_PASSWORD`
> - 🔎 **Look:** `govc about`, `govc ls`, `govc find / -type m`, `govc vm.info -r <vm>`
> - ✅ **Remember:** optional; never write the password into a script

---

## Step 13 — How the lab uses all of this

Now the words of the other guides have a meaning. Here is where each one appears:

| vSphere word | In the lab | Guide |
| --- | --- | --- |
| vSphere Client, vCenter, a user per person | `https://vcenter.example.com/ui`, your login | [GitLab, Step 3](GITLAB-VSPHERE.md#step-3--get-into-vsphere) |
| Datastore, upload an ISO | `iso/ubuntu-24.04…-live-server-amd64.iso` | [GitLab, Step 4](GITLAB-VSPHERE.md#step-4--put-the-ubuntu-iso-on-a-datastore) |
| New Virtual Machine, thin disk, port group, web console | the VMs `gitlab`, `runner`, `pfsense`, `applab`, installed by hand | [GitLab, Steps 5 and 6](GITLAB-VSPHERE.md#step-5--create-the-gitlab-vm), [sites, Steps 3 and 4](CLOUD.md#step-3--pfsense-the-firewall-and-the-only-door) |
| Port groups and VLANs | `VMNetwork` (public), `VLAN10` (private) | [sites, Step 2](CLOUD.md#step-2--the-plan-machines-addresses-names) |
| OVA, template, cloud-init | `ubuntu-24.04-cloud`, deployed from Ubuntu's URL, never started | [sites, Step 4](CLOUD.md#step-4--the-vm-applab-and-a-template-for-the-others) |
| A user for a program, a role, a permission | `terraform@vsphere.local`, `VSPHERE_USER`, `VSPHERE_PASSWORD` | [sites, Step 6](CLOUD.md#step-6--what-terraform-needs-a-vsphere-user-and-seven-names) |
| The inventory's names | the seven `VSPHERE_…` names of `site.env`, and `VSPHERE_FOLDER` | [sites, Step 6](CLOUD.md#step-6--what-terraform-needs-a-vsphere-user-and-seven-names) |
| Clone of a template, by the API | `app-staging`, `app-demo`, made by Terraform | [sites, Step 9](CLOUD.md#step-9--how-a-vm-is-born-terraform-cloud-init-ansible), [Terraform, Step 11](TERRAFORM.md#step-11--the-labs-module-terraformmodulesinstance-line-by-line) |
| Snapshot before a change | before a GitLab upgrade | [GitLab, Step 15](GITLAB-VSPHERE.md#step-15--backups-and-upgrades) |

**A click, and the same in Terraform.** The module `terraform/modules/instance` of the deploy repo does in code what
Step 11 did by hand. Each line of `main.tf` answers a page of the wizard:

![Each click of the wizard, and the line of Terraform that does it](../diagrams/vb-08-click-terraform.svg)

| You click | Terraform writes |
| --- | --- |
| choose the datacenter, the cluster, the resource pool | `data "vsphere_datacenter"`, `data "vsphere_compute_cluster"`, `data "vsphere_resource_pool"` |
| choose the datastore, the port group | `data "vsphere_datastore"`, `data "vsphere_network"` |
| right-click the template › New VM from This Template | `clone { template_uuid = … }` |
| name, CPU, memory | `name`, `num_cpus`, `memory` |
| disk size, Thin Provision | `disk { size = …, thin_provisioned = true }` |
| network card on a port group | `network_interface { network_id = … }` |
| the text cloud-init reads at the first start | `vapp { properties = { "user-data" = … } }` |
| Notes | `annotation = "… Created by Terraform … Do not edit by hand."` |
| Delete from Disk | `terraform destroy` |

The difference: the click is done once and forgotten; the file is in git, reviewed, and gives the same VM every time.

> **Cheatsheet — step 13**
> - ✋ **By hand:** `gitlab`, `runner`, `pfsense`, `applab`, the template
> - 🤖 **By Terraform:** `app-staging`, `app-demo`, clones of `ubuntu-24.04-cloud`
> - ✅ **Remember:** never change by hand a VM that Terraform made: change the file

---

## Step 14 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| The vSphere page does not open | Your IP is not in vCenter's allowed list | Have it added (the provider's console, or the firewall in front) |
| The VM has no network | Wrong port group, or **Connected** not ticked | Edit Settings › Network adapter: the right port group, Connected |
| Two VMs on the same VLAN cannot talk | One of them is on another port group | Compare the port groups in their Summary |
| The Summary shows no IP address | No VMware Tools in the VM | `sudo apt install open-vm-tools` |
| A VM is slow and its datastore fills up | A snapshot forgotten for weeks | Manage Snapshots › Delete All, at a quiet hour |
| The datastore is full, VMs freeze | Thin disks all grew | Delete old snapshots and test VMs; ask for more space |
| The space did not come back after deleting a VM | Remove from Inventory was used | Find its folder in Storage › Files, register it again and Delete from Disk, or ask the administrator |
| Edit Settings greys out CPU and memory | The VM is running | Shut Down Guest OS, change, Power On |
| A VM made from the template has no user and no address | The template was started once, or cloud-init got no text | Deploy the OVA again, never start it, convert it |
| Terraform: `… not found` | A name of `site.env` differs by one letter | Copy it again from the client, or from `govc ls` |
| Terraform: `permission denied` | The `terraform` user's role lacks a right, or not on the right object | Give the role on the datacenter (or the lab's folder and pool) |
| A VM rebooted alone at night | HA restarted it after a host failed | Check its services came back; look at its events |

---

## Words

| Word | Meaning |
| --- | --- |
| Hypervisor | The program that runs VMs on a physical server; ESXi is type 1 (it is the server's system) |
| Host | A physical server running ESXi |
| vCenter Server / vSphere Client | The manager of all hosts / its web page, `/ui` |
| Datacenter, cluster, resource pool, folder | The levels of the inventory: everything / hosts managed as one / a share of CPU and memory / a sorting folder |
| Datastore | Storage shared by the hosts, where VM files live |
| VMDK, VMX | A VM's disk file / its settings file |
| Thin, thick | A disk that takes only what is written / one that reserves everything |
| vNIC, VMXNET3 | A VM's network card / the fast model for Linux |
| Port group, VLAN | A named network on a virtual switch / the number that keeps networks apart |
| VMware Tools, open-vm-tools | The program inside a VM that talks to vSphere / its Linux package |
| Snapshot | A VM frozen at a moment, to revert to; not a backup |
| Clone, template | A full copy of a VM / a VM that can only be cloned |
| OVF, OVA | A VM in a standard format / the same in one file |
| vMotion, HA, DRS | Move a running VM / restart VMs of a dead host / choose hosts automatically |
| Role, permission | A list of rights / a user and a role on an object of the tree |
| govc | A command-line client of vCenter's API |

---

## Step 15 — Everything on one page

> - 🖥️ **VM:** a computer made of software; **ESXi** runs VMs on each **host**; **vCenter** manages the hosts; the **vSphere Client** is its web page
> - 🌳 **Inventory:** datacenter › cluster › resource pool › VMs; folders only sort
> - 💾 **Datastore:** VM files (`.vmx`, `.vmdk`); **thin** disks, watch the free space
> - 🔌 **Network:** vNIC (VMXNET3) → **port group** (one VLAN); vSphere gives no address
> - 🧭 **Client:** Hosts and Clusters · VMs and Templates · Storage · Networking; **Launch Web Console**; **Recent Tasks**
> - ⏻ **Power:** Shut Down Guest OS, not Power Off; **VMware Tools** = `open-vm-tools`
> - 🗑️ **Delete from Disk**, not Remove from Inventory; what Terraform made, Terraform deletes
> - 📸 **Snapshot** before a risky change, deleted within days; **not a backup**
> - 🧬 **Template:** clone only; the lab's `ubuntu-24.04-cloud` is never started
> - 🚑 **Cluster:** vMotion moves, HA restarts, DRS places: name a cluster, never a host
> - 👤 **Permissions:** one user per person, one per program, the smallest role on the smallest part of the tree
> - ⌨️ **govc:** `govc about`, `govc ls`, `govc vm.info -r <vm>`
>
> Next: [A company GitLab on VMware vSphere](GITLAB-VSPHERE.md), then [The lab's sites on vSphere](CLOUD.md).

Every menu, name, command and mistake of this page, on one printable page: the
**[vSphere cheatsheet](VSPHERE-CHEATSHEET.md)** ([中文](VSPHERE-CHEATSHEET.zh.md)).
