# VMware vSphere cheatsheet

**English** · [中文](VSPHERE-CHEATSHEET.zh.md) · The tutorial: [VMware vSphere for beginners](VSPHERE.md) · Also: [Terraform cheatsheet](TERRAFORM-CHEATSHEET.md) · Next: [A company GitLab on VMware vSphere](GITLAB-VSPHERE.md)

Everything of [the tutorial](VSPHERE.md), on one page you can print. Each section points to the step that explains
it. Menu names are written as on screen (vSphere 8).

![You, Terraform and govc all talk to vCenter, never to the hosts](../diagrams/vb-02-who-is-who.svg)

## 1. Who is who ([Step 2](VSPHERE.md#step-2--vmware-vsphere-esxi-vcenter-who-is-who))

| Name | What it is |
| --- | --- |
| **VMware** | the company (Broadcom since 2023) |
| **vSphere** | the platform: ESXi + vCenter |
| **ESXi** | the hypervisor (type 1) on each physical server, called a **host** |
| **vCenter Server** | manages all the hosts: one login, clusters, templates, permissions, the API |
| **vSphere Client** | vCenter's web page: `https://vcenter.example.com/ui` |
| **VMware Tools** | the program inside a VM that talks to vSphere; on Linux, `open-vm-tools` |

You, Terraform and `govc` all talk to **vCenter**, never to a host.

## 2. The inventory, and the names Terraform asks for ([Step 3](VSPHERE.md#step-3--the-inventory-where-a-vm-lives))

```
vcenter.example.com
└── Datacenter1                 VSPHERE_DATACENTER
    └── Cluster1                VSPHERE_CLUSTER
        ├── esx01, esx02 …      hosts: DRS chooses, you never name one
        └── Resources           VSPHERE_RESOURCE_POOL = Cluster1/Resources/<pool>, in the lab …/lab/apps
            └── VMs
```

| `site.env` line | Read it in |
| --- | --- |
| `VSPHERE_SERVER` | the Client's address, without `https://` and `/ui` |
| `VSPHERE_DATACENTER` | 📍 Hosts and Clusters: the second line of the tree |
| `VSPHERE_CLUSTER` | under the datacenter |
| `VSPHERE_RESOURCE_POOL` | `<cluster>/Resources`, then `/<pool>` if you have one |
| `VSPHERE_DATASTORE` | 📍 Storage |
| `VSPHERE_NETWORK` | 📍 Networking: the private port group (`VLAN10`) |
| `VSPHERE_TEMPLATE` | 📍 VMs and Templates: `ubuntu-24.04-cloud` |
| `VSPHERE_FOLDER` | 📍 VMs and Templates: the folder of Terraform's VMs, `devops/apps`; empty = the datacenter's root |

Copy each name **exactly**, capitals and spaces included, or from `govc ls`.

## 3. Where to click ([Step 6](VSPHERE.md#step-6--a-tour-of-the-vsphere-client))

| To | 📍 Path |
| --- | --- |
| create a VM | Hosts and Clusters › right-click the cluster › **New Virtual Machine** |
| deploy an OVA (the Ubuntu cloud image) | Hosts and Clusters › right-click the cluster › **Deploy OVF Template** |
| make a template of a VM | right-click the VM › **Template › Convert to Template** |
| a VM from a template | right-click the template › **New VM from This Template** |
| see a VM's IP, hardware, notes | the VM › **Summary** |
| its screen | the VM › **Launch Web Console** |
| change CPU, memory, disk, network, ISO | the VM › **Actions › Edit Settings** |
| snapshots | the VM › **Actions › Snapshots › Take Snapshot / Manage Snapshots** |
| graphs and events | the VM › **Monitor** |
| upload an ISO, see a VM's files | Storage › the datastore › **Files** › Upload Files |
| a port group's VMs | Networking › the port group › **VMs** |
| what happened, and why it failed | **Recent Tasks**, at the bottom of every page |
| users · roles · permissions | Administration › Single Sign On › **Users and Groups** · Access Control › **Roles** · an object › **Permissions** |

## 4. Power and delete ([Step 7](VSPHERE.md#step-7--the-life-of-a-vm))

| Use | Not | Because |
| --- | --- | --- |
| **Shut Down Guest OS** | Power Off | Power Off pulls the plug |
| **Restart Guest OS** | Reset | Reset is the reset button |
| **Delete from Disk** | Remove from Inventory | Remove only hides the VM; its files stay |
| `terraform destroy` | Delete from Disk | on a VM Terraform made: its state must know |

**Edit Settings:** a disk can be added or grown while the VM runs, never shrunk; CPU and memory usually need the VM
shut down. After a disk grows, Ubuntu needs `growpart` + `resize2fs` (cloud-init does it at the first start).

## 5. Storage ([Step 4](VSPHERE.md#step-4--storage-datastores-and-the-files-of-a-vm))

| File in the VM's folder | Holds |
| --- | --- |
| `<vm>.vmx` | the settings |
| `<vm>.vmdk` + `<vm>-flat.vmdk` | the disk |
| `<vm>-000001.vmdk` | a snapshot's delta disk |
| `vmware.log` | the last starts: read it when a VM will not start |

| Disk | Takes | Use |
| --- | --- | --- |
| **Thin** | only what is written | the lab, most VMs; watch the datastore's free space |
| Thick lazy zeroed | everything at once | space guaranteed |
| Thick eager zeroed | everything, zeroed first | when a product asks for it |

## 6. Network ([Step 5](VSPHERE.md#step-5--network-virtual-switches-port-groups-vlans))

| Piece | Remember |
| --- | --- |
| vNIC | the VM's card: **VMXNET3** for Linux, **Connected** and **Connect At Power On** ticked |
| Port group | the only network choice of a VM; usually one VLAN |
| VLAN | two VLANs talk only through a router |
| Addresses | vSphere gives none: the installer, cloud-init or a DHCP server does |
| The lab | `VMNetwork` = public, only `pfsense` WAN · `VLAN10` = private, `10.10.0.0/24`, everything else |

![The lab's two port groups: pfSense is the only door to the private VLAN](../diagrams/vb-04-network.svg)

## 7. Snapshots, clones, templates ([Step 8](VSPHERE.md#step-8--snapshots-clones-templates-and-ova-files))

| Thing | Rule |
| --- | --- |
| **Snapshot** | just before a risky change; **Revert** if it failed, **Delete** (merge) if it works; none older than a week |
| A snapshot is **not a backup** | same datastore as the VM; backups go elsewhere (S3, another site) |
| **Clone** | a full, independent copy with a new name |
| **Template** | can only be cloned; the lab's `ubuntu-24.04-cloud` is **never started** (every clone would carry the traces of that start) |
| **OVA / OVF** | a VM in one file / in a folder; Deploy OVF Template · Export OVF Template |

## 8. The cluster ([Step 9](VSPHERE.md#step-9--what-a-cluster-does-for-you-vmotion-ha-drs))

| Feature | Does | So |
| --- | --- | --- |
| **vMotion** | moves a running VM to another host | its host changes; nothing stops |
| **Storage vMotion** | moves a running VM's disks | its datastore changes |
| **HA** | restarts a dead host's VMs elsewhere | services must start alone at boot |
| **DRS** | chooses the host | name a cluster and a pool, never a host |
| **Maintenance mode** | empties a host before its updates | nothing, if all goes well |

## 9. Permissions ([Step 10](VSPHERE.md#step-10--users-roles-and-permissions))

**User** (or group) + **role** (a list of rights) + **object** of the tree = a **permission**, propagated downwards.

- 🙋 one user per person, never shared;
- 🤖 one user per program: `terraform@vsphere.local`, its password in the masked CI/CD variable `VSPHERE_PASSWORD`;
- 🔒 the smallest role, on the smallest part of the tree (the lab's folder or pool, not the whole vCenter).

## 10. `govc` ([Step 12](VSPHERE.md#step-12--the-command-line-govc))

```powershell
$env:GOVC_URL      = "vcenter.example.com"
$env:GOVC_USERNAME = "alice@vsphere.local"
$env:GOVC_PASSWORD = Read-Host "vSphere password"
$env:GOVC_INSECURE = "1"          # only if vCenter's certificate is not signed by an authority
```

| Command | Does |
| --- | --- |
| `govc about` | vCenter's version: the login works |
| `govc ls /` · `govc ls /Datacenter1/vm` | the tree: `/vm`, `/host`, `/datastore`, `/network` |
| `govc find / -type m` | every VM and template |
| `govc vm.info -r <vm>` | CPU, memory, power, IP, resources |
| `govc datastore.info` | capacity and free space |
| `govc vm.power -s <vm>` · `-on <vm>` | Shut Down Guest OS · Power On |
| `govc snapshot.create -vm <vm> <name>` · `snapshot.tree -vm <vm>` | take · list snapshots |

## 11. In the lab ([Step 13](VSPHERE.md#step-13--how-the-lab-uses-all-of-this))

| VM | Made | Port group | Address |
| --- | --- | --- | --- |
| `gitlab`, `runner` | by hand ([GitLab guide](GITLAB-VSPHERE.md)) | `VMNetwork` | `203.0.113.2`, `.3` |
| `pfsense` | by hand ([sites, Step 3](CLOUD.md#step-3--pfsense-the-firewall-and-the-only-door)) | `VMNetwork` + `VLAN10` | `203.0.113.4` · `10.10.0.1` |
| `applab` | by hand ([sites, Step 4](CLOUD.md#step-4--the-vm-applab-and-a-template-for-the-others)) | `VLAN10` | `10.10.0.10` |
| template `ubuntu-24.04-cloud` | Deploy OVF Template, never started | `VLAN10` | none |
| `app-staging` | by Terraform (`infra:staging`) | `VLAN10` | `10.10.0.20` |
| `app-demo` | by Terraform (`<lab>:infra`) | `VLAN10` | `10.10.0.30` |

![Each click of the wizard, and the line of Terraform that does it](../diagrams/vb-08-click-terraform.svg)

## 12. When it goes wrong ([Step 14](VSPHERE.md#step-14--mistakes-every-beginner-makes))

| Symptom | First thing to do |
| --- | --- |
| the vSphere page does not open | have your IP added to vCenter's allowed list |
| the VM has no network | Edit Settings › Network adapter: right port group, **Connected** |
| no IP address in Summary | `sudo apt install open-vm-tools` |
| the VM is slow, the datastore fills up | Manage Snapshots: delete old snapshots |
| space not back after deleting a VM | it was Remove from Inventory: find its folder in Storage › Files |
| CPU and memory greyed out | Shut Down Guest OS first |
| a clone of the template has no user, no address | the template was started once: deploy the OVA again |
| Terraform: `… not found` | a name of `site.env` is wrong by one letter |
| Terraform: `permission denied` | the role of `terraform` lacks a right, or is on the wrong object |
| a VM rebooted alone | HA after a host failure: check its services and events |
| Terraform fails, the message is vague | Recent Tasks: the task "Clone virtual machine" and its error |

## 13. Five rules

1. 🔑 **One user per person, one per program**, with the smallest role on the smallest part of the tree.
2. ⏻ **Shut Down Guest OS, Delete from Disk**: never the plug, never Remove from Inventory to free space.
3. 📸 **A snapshot before a risky change, deleted within days**, and never in place of a backup.
4. 🧬 **Never start the template**; let Terraform clone it.
5. 🤖 **No change by hand to a VM Terraform made**: change the file, and let `terraform destroy` delete it.
