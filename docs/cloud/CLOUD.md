# The lab's sites on OVHcloud

**English** · [中文](CLOUD.zh.md) · Back to [the tutorial](../local/TUTORIAL.md)

> **⚠️ Not yet run on a real vSphere, pfSense or company GitLab** (22 December 2026). Only parts of this guide were
> checked, on a PC: the paragraph **What was tested, and what was not**, below, lists them. Expect small differences in
> menus and messages, and try the steps on machines you can afford to lose before you trust them with a real site.

Open Docker Desktop on the lab's PC and you see five groups. One of them, `applab`, held GitLab and its runner, next to
MinIO and MySQL; your company now has a GitLab and a runner for real, built in
[A company GitLab on OVHcloud vSphere](GITLAB-VSPHERE.md). This guide gives the **four other groups** a real place on
OVHcloud: a firewall for `app-gateway`, one VM for `app-staging`, one VM for production (`app-demo-vm`, with
`app-prod-demo` inside), a MySQL on each of those two VMs, and a storage service that OVHcloud runs for you in place
of MinIO. You build the gateway, one VM and a template by hand. After that the pipelines create the other VMs and
install the sites. The layout follows a real production repo: Terraform makes the servers, each server keeps its own
database with a backup every night, and a monitoring stack watches it all. You need the two VMs of the vSphere guide,
an administrator account on that GitLab, a Public Cloud project at OVHcloud, and the Linux of the lab (a terminal,
`ssh`, a text editor).

| What Docker showed | Its place on OVHcloud | Who creates it | Step |
| --- | --- | --- | --- |
| `app-gateway` | The VM `pfsense`: a firewall with HAProxy, the only public door | you, in pfSense's own pages | 3, 10 |
| `app-staging` | The VM `staging`: one front and one back | Terraform creates the VM (`infra:staging`); `deploy:staging` installs the site | 11 |
| `app-demo-vm` | The VM `prod`: a real server now, not a container | Terraform creates it (`demo:infra`); `demo:socle` prepares it | 12 |
| `app-prod-demo` | Two fronts and two backs, on the VM `prod` | the job `demo:deployer`, with Ansible | 12 |
| `applab-mysql` | A MySQL container on each of the two VMs, with a backup every night | Ansible, in `infra:staging` and `demo:socle` | 11, 12 |
| `applab-minio` | OVHcloud Object Storage (S3) | you, in the Control Panel | 7 |
| `applab-runner` | The VM `applab`: the lab's own runner, and the monitoring | you; the job `ops:apply` for the monitoring | 5, 8, 13 |

![Each of the four groups in a place of its own, behind one gateway](../diagrams/cloud-01-what-you-build.svg)

**The whole chain, in one picture.** Once the places exist, this is what happens at every push and at every release;
the dots replay the story. Green is what a push does by itself, up to staging; purple is a release, which takes one
click and goes up to production.

![From git push to production: GitLab, its runner, the staging VM and the prod VM](../diagrams/devops-flow.svg)

**How to read this guide.** The pictures move: dots travel along the arrows and replay the story, again and again.
Each picture says at its bottom what its colours mean. A **📍 path** names a page
of GitLab, of vSphere, of pfSense or of the OVHcloud Control Panel. Each command block says where it runs. Each step
ends with a **cheatsheet** box; Step 15 gathers them on one page.

**What was tested, and what was not.** The lab's deploy repo was written for one Docker that holds everything. This
guide uses a second repo made for this layout, `deploy-cloud` (Step 11). On the lab's PC: that repo passes its own
checks; Terraform accepts the description of the VMs, but created none; the three Ansible playbooks pass the syntax
check, but ran on no machine; the database container and its backup script ran for real (backups, rotation, a dump
that holds the data); the monitoring agent pushed its numbers and logs to a Prometheus and a Loki, and the
seven alert rules loaded. **Nothing was
run on OVHcloud**: not vSphere, not cloud-init, not pfSense, not the Object Storage, not Docker over SSH between
VMs, not the pipelines on a company GitLab. Menu names of vSphere, of pfSense and of the Control Panel change
between versions. If a step behaves differently for you, start with the table **Mistakes every beginner makes**.

**Words used on every page.** Replace them with yours:

| In this guide | Yours |
| --- | --- |
| `gitlab.example.com` | The address of your company GitLab |
| `staging.example.com`, `demo.example.com` | The public names of the two sites |
| `grafana.example.com` | The public name of the monitoring's pages |
| `203.0.113.4` | A free public address of your OVHcloud IP block, for pfSense |
| `203.0.113.14` | The gateway of that block ([the vSphere guide](GITLAB-VSPHERE.md), Step 7) |
| `10.10.0.0/24` | The private network of this guide: any private range you do not use yet |
| `<office IP>` | The public address your PC goes out with (https://ifconfig.me shows it) |
| `admin` | Your Linux user on the VMs |

---

## Step 1 — From one Docker to a place for each piece

On your PC, one Docker held everything, and the pieces found each other by Docker name. On OVHcloud each piece has a
machine or a service of its own, and they find each other by **address**.

| | On your PC | On OVHcloud |
| --- | --- | --- |
| The door | the container `app-gateway` (HAProxy), on `localhost` | pfSense on a public address, with real names and a certificate every browser trusts |
| Staging | two containers next to the others | two containers on the VM `staging` |
| Production | a container that behaves like a server, with four containers | the VM `prod`, with four containers |
| The database | one container `applab-mysql` for everybody, reached as `mysql` | a MySQL container on each VM, reached as `mysql` by that VM's back only, and saved every night |
| The files | the container `applab-minio`, reached as `s3` | an S3 service, reached by its address, over HTTPS |
| The jobs | on your PC's Docker, which also held the sites | on the VM `applab`, which holds no site: it sends orders |

**Who talks to whom.** The picture plays two stories, one after the other. In green, a visit: it comes in through
pfSense to a site, whose back reads its database on the same VM and its files in the S3 storage, by going out
through pfSense. In purple, a deployment: GitLab hands the job to `applab`, which installs on the two VMs over SSH.

![The sites on OVHcloud: pfSense, the three VMs, their databases and S3, and who talks to whom](../diagrams/cloud-architecture.svg)

**What does not change:** the three repos' pipelines, the release files, `staging:bump`, the button `demo:lancer`,
Terraform that creates the server, Ansible that prepares it, and one database and one bucket per environment, each
with a user of its own.

**What you do by hand, and why.** Four things: the gateway, the VM that runs the jobs (a job cannot create the
machine it runs on), a template to clone, and the buckets. Everything else is created by the pipelines: the staging
VM, the lab's VM, their databases, their backups, the monitoring.

**A fresh GitLab.** The company GitLab has never seen the lab: no project, no image, no pipeline history. Step 8
creates the projects, Step 11 pushes the code, and Step 12 shows what an empty registry means for production.

> **Cheatsheet — step 1**
> - 🧩 **One place per piece:** pfSense, three VMs (two of them made by Terraform), an S3 storage
> - 🔗 **Addresses, not Docker names:** the pieces no longer share a Docker
> - 🏗️ **By hand, once:** the gateway, one VM, a template, the buckets · **by the pipelines:** the rest
> - ✅ **Remember:** nothing here replaces the vSphere guide: its GitLab and its runner stay as they are

---

## Step 2 — The plan: machines, addresses, names

Write the plan before you click. Every later step reads its values from here.

| VM | Created by | vCPU | Memory | Disk | Address |
| --- | --- | --- | --- | --- | --- |
| `pfsense` | you (Step 3) | 2 | 2 GB | 20 GB | `203.0.113.4` on **VMNetwork**, `10.10.0.1` on the private network |
| `applab` | you (Step 4) | 4 | 8 GB | 80 GB | `10.10.0.10` |
| `app-staging` | Terraform (Step 11) | 2 | 4 GB | 40 GB | `10.10.0.20` |
| `app-demo` | Terraform (Step 12) | 2 | 4 GB | 40 GB | `10.10.0.30` |

This guide calls the last two "the VM `staging`" and "the VM `prod`"; `app-staging` and `app-demo` are their names
in vSphere.

| Name | Points to | For |
| --- | --- | --- |
| `staging.example.com` | `203.0.113.4` | the staging site |
| `demo.example.com` | `203.0.113.4` | the lab demo, in production |
| `grafana.example.com` | `203.0.113.4` | the monitoring's pages, for your office only |

Ask your DNS administrator for the three records today: Step 10 needs them, and they take time to spread.

| Service | Where you order it | Size to start |
| --- | --- | --- |
| Object Storage (S3) | Control Panel, Public Cloud | two buckets, a few megabytes |

**The private network** is one of the VLAN port groups your Hosted Private Cloud comes with (for example `VLAN10`,
in 📍 **vSphere › Networking**). A VM on it has no public address: it reaches the internet through pfSense, and the
internet reaches it only where pfSense has a rule.

> **Cheatsheet — step 2**
> - 🖥️ **Four VMs:** `pfsense` and `applab` by hand; `app-staging` and `app-demo` by Terraform
> - 🌐 **Three names**, one public address: the two sites and Grafana → `203.0.113.4`
> - ☁️ **One service:** an S3 storage; the databases live on the VMs
> - ✅ **Remember:** only pfSense has a public address

---

## Step 3 — pfSense: the firewall, and the only door

pfSense is a free firewall system. Here it does three jobs: it lets the private VMs go out, it lets you in by SSH,
and (Step 10) it receives the visitors of the sites.

**Create the VM.** Download the pfSense CE installer (an ISO) from Netgate and upload it to your datastore, as in
[the vSphere guide](GITLAB-VSPHERE.md), Step 4. Then 📍 **Hosts and Clusters › right-click your cluster › New
Virtual Machine**, as in its Step 5, with these differences:

| Setting | Value |
| --- | --- |
| Name | `pfsense` |
| Guest OS | Other, **FreeBSD 14 (64-bit)** |
| CPU, memory, disk | 2, 2 GB, 20 GB Thin Provision |
| Network adapter 1 | **VMNetwork** |
| Add New Device › Network Adapter | the private port group (`VLAN10`) |
| CD/DVD | the pfSense ISO, **Connect At Power On** |

**Install it.** Power on, then **Launch Web Console**. The screens of the installer change with its version. Today's
one downloads pfSense, so it needs the internet, and it asks for the network first:

1. Accept the licence, choose **Install**.
2. **WAN** is the first adapter (`vmx0`, or `em0`). There is no DHCP on it: set **Interface Mode** to **STATIC**, the
   address to `203.0.113.4/28`, the gateway to `203.0.113.14`, and a DNS server, for example `1.1.1.1`.
3. **LAN** is the second adapter (`vmx1`, or `em1`): static, `10.10.0.1/24`, its DHCP server **off**.
4. Choose **Install CE**, keep the defaults for the disk, reboot, and remove the ISO (**Edit Settings › CD/DVD**).

pfSense keeps these answers, or asks at its first start which adapter is which. **Check the order**: pfSense does not
know the names of your port groups, only MAC addresses. In vSphere, open **Edit Settings › Network adapter 1** and read
its **MAC Address**: the console must show the same one for WAN. Do the same for adapter 2 and LAN.

⚠️ **Always assign both.** With WAN alone, pfSense opens its web pages on WAN, to the whole internet, while the
password is still the default one.

Then, in the menu of the console, set or check the addresses:

| Menu choice | What to enter |
| --- | --- |
| **2) Set interface(s) IP address**, WAN | no DHCP; `203.0.113.4`, 28 bits; gateway `203.0.113.14`; default gateway: `y`; no IPv6; no DHCP server; revert to HTTP: `n` |
| **2) Set interface(s) IP address**, LAN | `10.10.0.1`, 24 bits; no gateway; no IPv6; no DHCP server; revert to HTTP: `n` |
| **8) Shell** | `easyrule pass wan tcp <office IP> 203.0.113.4 443` |

Answer `n` each time it asks to **revert to HTTP**: with `y`, the pages leave port 443 and your password travels in
clear. Some versions skip one of these questions.

The last line of the table opens pfSense's web pages to your office only. Open `https://203.0.113.4` (the browser
warns: the certificate is pfSense's own), log in as `admin` with the password `pfsense`, follow the wizard (keep the
values of WAN and LAN: they are the console's), and **change the password** when it asks.

**Free ports 80 and 443 for the sites.** pfSense's own pages sit on port 443, where the sites must be.

1. 📍 **Firewall › Aliases › Add**: name `office`, type Host(s), your `<office IP>`.
2. 📍 **Firewall › Rules › WAN › Add**: Pass, protocol TCP, source `office`, destination **This firewall**, port
   `8443`. Save, **Apply Changes**. Open this door **before** you move the pages, or you lock yourself out.
3. 📍 **System › Advanced › Admin Access**: **TCP port** `8443`, tick **Disable webConfigurator redirect rule**,
   **Save**. The pages are now at `https://203.0.113.4:8443`.
4. Back in **Firewall › Rules › WAN**, delete the rule that `easyrule` made for port 443, then **Apply Changes**: until
   then, the old rule still works.

**The SSH door.** The VMs have no public address, so pfSense forwards one port to `applab`. The two other VMs
accept one user and one key, the pipelines': you reach them from `applab` (Step 9).
📍 **Firewall › NAT › Port Forward › Add**:

| Interface | Protocol | Source | Destination port | Redirect target IP | Redirect target port |
| --- | --- | --- | --- | --- | --- |
| WAN | TCP | `office` | `2210` | `10.10.0.10` | `22` |

(The source is under **Display Advanced**. Leave **Filter rule association** on *Add associated filter rule*.)
**Save**, then **Apply Changes**: before that, the door stays closed.

Going **out** needs nothing: pfSense hides the private VMs behind its public address by default (outbound NAT), so
the internet sees all three as `203.0.113.4`.

![The doors of pfSense: what comes in, and where it goes](../diagrams/cloud-03-doors.svg)

> **Cheatsheet — step 3**
> - 🧱 **VM `pfsense`:** FreeBSD guest, adapter 1 on VMNetwork (WAN), adapter 2 on the private network (LAN);
>   check them by their MAC addresses, and always assign both
> - 🔑 **Console:** WAN `203.0.113.4/28`, LAN `10.10.0.1/24`, never back to HTTP, then `easyrule` for your office
> - 🚪 **Pages on 8443**, from the alias `office` only; port 2210 leads to the SSH of `applab`; after each
>   change of a rule, **Apply Changes**
> - ✅ **Remember:** change the password `pfsense` before anything else

---

## Step 4 — The VM `applab`, and a template for the others

Two things are made by hand here: the one VM that runs the jobs, and the model Terraform will clone.

**The VM `applab`.** Create it as in [the vSphere guide](GITLAB-VSPHERE.md), Steps 5 and 6, with the size of Step 2
and two differences:

| Setting | Value |
| --- | --- |
| Network (vSphere wizard) | the private port group (`VLAN10`), not VMNetwork |
| IPv4 (Ubuntu installer, **Manual**) | Subnet `10.10.0.0/24`; Address `10.10.0.10`; Gateway `10.10.0.1`; Name servers `10.10.0.1` |

Tick **Install OpenSSH server**, user `admin`. At the end, **Reboot Now**, then remove the ISO (**Edit Settings ›
CD/DVD drive 1 › Client Device**), as in that guide's Step 6. **On the PC**, describe its door once, in
`C:\Users\<you>\.ssh\config`:

```
Host applab
    HostName 203.0.113.4
    Port 2210
    User admin
```

Give it your key (no key yet? `ssh-keygen -t ed25519` makes one). This command still asks for `admin`'s password:

```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh applab "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys"
```

**Test the key before you close the passwords**: `ssh applab` must now open the VM **without asking for a password**. If
it still asks, stop here and give the key again. Only then, on `applab`, close password logins, as the vSphere guide's
Step 16 asks:

```bash
echo 'PasswordAuthentication no' | sudo tee /etc/ssh/sshd_config.d/00-keys-only.conf
sudo systemctl restart ssh
sudo sshd -T | grep -i '^passwordauthentication'    # passwordauthentication no
```

Keep this window open and try `ssh applab` in a second one. If it fails, delete the file `00-keys-only.conf` in the
first window and restart `ssh`. Locked out of both? The VM's web console in vSphere still takes the password.

Then update it:

```bash
sudo apt update && sudo apt full-upgrade -y
ping -c 3 1.1.1.1
[ -f /var/run/reboot-required ] && sudo reboot      # a new kernel: log in again after a minute
```

`ping` answers: the VM goes out through pfSense.

**A place of their own for Terraform's VMs.** Terraform will create VMs and delete them. Give it a folder and a resource
pool where nothing else lives, so that its rights can stop there (Step 6). Skip what you already have:

1. 📍 **VMs and Templates › right-click your datacenter › New Folder › New VM and Template Folder**: `devops`. Then
   right-click `devops` › **New Folder**: `apps`.
2. 📍 **Hosts and Clusters › right-click your cluster › New Resource Pool**: `lab`, its values as they are. Then
   right-click `lab` › **New Resource Pool**: `apps`.

`gitlab`, `runner`, `pfsense` and `applab` stay **outside** `apps`: they are yours, not Terraform's.

**The template.** Ubuntu publishes a **cloud image**: a disk with Ubuntu already installed, which sets itself up at
its first start from a text it is given (a program called **cloud-init** reads that text). Terraform clones this
image to make each VM, and gives each clone its own text.

1. In 📍 **vSphere › Hosts and Clusters › right-click the pool `apps` › Deploy OVF Template**, choose **URL** and paste
   `https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.ova`. If vSphere cannot reach the
   address, download the file on your PC and choose **Local file**.
2. Name it `ubuntu-24.04-cloud`. Folder: `devops/apps`. Storage: your datastore, **Thin Provision**. Network: the private port group.
3. On the page **Customize template**, leave every field empty.
4. When the task is finished, do **not** power the VM on. 📍 **Right-click it › Template › Convert to Template**.

A template that was started once is no longer new: it keeps the traces of that start (its machine ID, its logs), and
every clone would carry them. If that happened, delete the VM and deploy the image again.

> **Cheatsheet — step 4**
> - 🖥️ **`applab`:** Ubuntu Server 24.04 by hand, `10.10.0.10`, gateway and DNS `10.10.0.1`; `ssh applab` from the PC
> - 🔐 **On it:** your key, **tested**, then `PasswordAuthentication no`; `full-upgrade`, and a reboot for a new kernel
> - 🧬 **Template `ubuntu-24.04-cloud`:** the Ubuntu cloud image, deployed from its URL, never started, converted
> - 📁 **For Terraform only:** the folder `devops/apps` and the pool `lab/apps`, with the template in them
> - ✅ **Remember:** `applab` is the only VM you install; Terraform clones the template for the others

---

## Step 5 — The lab's runner: the VM `applab`

The runner of the vSphere guide gives each job a fresh container that sees nothing else. The lab's jobs need more:
they build images and start helper containers, so they need the **Docker socket** of their runner's machine. A job
that holds that socket controls the machine, which is why the lab gets a runner VM of its own, with no site and no
data on it. **On `applab`**:

```bash
sudo apt install -y docker.io git
curl -fsSL https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh | sudo bash
sudo apt install -y gitlab-runner
sudo usermod -aG docker $USER
exit
```

Log in again (`ssh applab`) and check that this VM reaches GitLab and its registry:

```bash
docker run --rm hello-world
curl -s -o /dev/null -w '%{http_code}\n' https://gitlab.example.com/users/sign_in     # 200
curl -s -o /dev/null -w '%{http_code}\n' https://gitlab.example.com:5050/v2/           # 401
```

`401` is the right answer: the registry is there and asks who you are. If both time out, GitLab's firewall is
closed to this VM. **On the VM `gitlab`**, let pfSense's address in:

```bash
sudo ufw allow from 203.0.113.4 to any port 443 proto tcp
sudo ufw allow from 203.0.113.4 to any port 5050 proto tcp
```

**Bring the lab's files.** The VM needs `bootstrap.py` and `status.py`, nothing secret. **On the PC**, in
`devops-lab` (a bundle holds commits only: commit first):

```powershell
git bundle create ..\devops-lab.bundle main
scp ..\devops-lab.bundle applab:
```

**On `applab`**:

```bash
git clone -b main devops-lab.bundle devops-lab
cd devops-lab
mkdir -p secrets
sed -i 's#http://127.0.0.1:8929#https://gitlab.example.com#' bootstrap.py status.py
grep -n '^API' bootstrap.py status.py
```

The two scripts were written for a GitLab on the same machine; `sed` gives them the real address, and `grep` shows
it twice. The runner itself is registered in Step 8, once GitLab knows the lab.

> **Cheatsheet — step 5**
> - 🐳 **`applab`:** `docker.io`, `git`, `gitlab-runner`; your user in the group `docker`
> - 🧪 **Check:** `200` from GitLab, `401` from `gitlab.example.com:5050/v2/`
> - 📦 **The lab's files:** `git bundle` on the PC, `scp`, `git clone`, then `sed` the API address
> - ✅ **Remember:** this VM holds the Docker socket for the jobs, and nothing worth stealing

---

## Step 6 — What Terraform needs: a vSphere user, and seven names

Terraform will talk to vCenter, the server behind the vSphere Client, from a job on `applab`. It needs an account,
the right to connect, and the exact names of the places where a VM goes.

**An account.** In the **OVHcloud Control Panel**: 📍 **Hosted Private Cloud › your service › Users › Create a
user**. Name it `terraform` and give it a long password, kept in your password manager. Its full name ends with your
service's name, as the panel shows it. Ask when the password expires: vCenter's own users change theirs every 90 days
by default, and on that day `VSPHERE_PASSWORD` must change too (Step 8).

**Its rights: only what a clone needs.** The panel offers the right to read and write on the whole datacenter: that is
more than Terraform needs. If you may add permissions in vCenter, use a small role instead:

1. 📍 **Administration › Access Control › Roles › New**: name `terraform-lab`, with these privileges only (vSphere 8's
   names; yours may differ):

   | Group | Privileges |
   | --- | --- |
   | Datastore | Allocate space, Browse datastore |
   | Network | Assign network |
   | Resource | Assign virtual machine to resource pool |
   | Virtual machine › Edit Inventory | Create from existing, Remove |
   | Virtual machine › Change Configuration | Add new disk, Change CPU count, Change Memory, Change Settings, Extend virtual disk, Set annotation, Change Swapfile placement |
   | Virtual machine › Provisioning | Deploy template |
   | Virtual machine › Interaction | Power on, Power off, Configure CD media |
   | vApp | vApp application configuration |
   | Profile-driven storage | View |

2. Give it on **four objects**, each time 📍 **the object › Permissions › Add**: the user `terraform`, the role
   `terraform-lab`, **Propagate to children** ticked: the pool `apps` (Hosts and Clusters), the folder `apps` (VMs and
   Templates), your datastore (Storage), the port group `VLAN10` (Networking).
3. On the **datacenter**, the same user with the role **Read-only**, **Propagate to children not ticked**: Terraform
   must find the names, no more. If it does not find the cluster, do the same on the cluster.

A job fails with a permission error? Add the one privilege it lacks, not **Administrator**.

Terraform can now create and delete VMs in `apps`, and nowhere else: `gitlab`, `runner`, `pfsense` and `applab` are out
of its reach. That holds only if its VMs are created there: give the pool **and** the folder in `site.env`, below.
Without the folder, the VMs go to the root of the datacenter, and the first job is refused.

If your provider lets you choose only "read and write", take it: the password then stays in the masked and protected
variable of Step 8, and nowhere else.

**The right to connect.** vCenter answers only to the addresses of a list. On 📍 **Security**, add `203.0.113.4`:
the jobs of `applab` go out as pfSense's address.

**The seven names.** Open the vSphere Client and copy each name exactly, capitals and spaces included. You write
them into `site.env` in Step 11:

| Line of `site.env` | Where to read it |
| --- | --- |
| `VSPHERE_SERVER` | the address of the vSphere Client, without `https://` and without `/ui` |
| `VSPHERE_DATACENTER` | 📍 **Hosts and Clusters**: the second line of the tree |
| `VSPHERE_CLUSTER` | under the datacenter: usually `Cluster1` |
| `VSPHERE_RESOURCE_POOL` | the cluster's name, `/Resources`, then the pool of Step 4: `Cluster1/Resources/lab/apps` |
| `VSPHERE_DATASTORE` | 📍 **Storage**: the datastore of Step 4 |
| `VSPHERE_NETWORK` | 📍 **Networking**: the private port group (`VLAN10`) |
| `VSPHERE_TEMPLATE` | 📍 **VMs and Templates**: `ubuntu-24.04-cloud` (`not found`? Give its path: `devops/apps/ubuntu-24.04-cloud`) |

And one line more, the place of the VMs:

| Line of `site.env` | What to write |
| --- | --- |
| `VSPHERE_FOLDER` | the folder of Step 4, without the datacenter: `devops/apps`. Left empty, the VMs go to the root of the datacenter |

A VM that already exists moves to the new folder and pool at its next `infra` job. A change of pool must be approved
(`PROD_REPLACE_VM=1`): read the plan first, it must say `will be updated in-place`, never `must be replaced`.

Check from **`applab`** that vCenter answers this VM:

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://pcc-xxxxxxxx.ovh.com/ui/     # 200, or 302
```

A timeout means the address of pfSense is not in the list yet.

> **Cheatsheet — step 6**
> - 👤 **User `terraform`:** Hosted Private Cloud › Users; the small role `terraform-lab`, on the pool and the folder `apps`,
>   the datastore and the port group only
> - 🛡️ **Security:** `203.0.113.4` may reach vCenter
> - 📝 **Seven names:** server, datacenter, cluster, resource pool, datastore, network, template; and the folder
> - ✅ **Remember:** a name with one wrong letter fails at the first job, with the name in the message

---

## Step 7 — The files: an S3 storage

Each environment gets a bucket and an S3 user of its own, as in the lab. In the Control Panel,
📍 **Public Cloud › your project › Object Storage**:

1. On the users tab (**S3 users**, or **S3 Policy Users** in older versions of the panel), create two users:
   `app-staging` and `app-demo`. For each, copy the **access key** and the **secret key**: the secret key is shown
   once.
2. Create two buckets with the **S3 API**, in one region: `app-staging-media`, linked to the user `app-staging`, and
   `app-demo-media`, linked to `app-demo`. A bucket name must be free in the whole region: if one is taken, put your
   company's name in front (`acme-app-staging-media`) and remember it for Step 11.
3. Open one bucket and copy its **endpoint** (it looks like `https://s3.gra.io.cloud.ovh.net`) and its **region**
   (`gra` in that example).
4. Give each user a policy that names its own bucket only: on the user's row, **⋯ › Import JSON file**, with this
   file (replace the bucket's name, twice):

```json
{
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:ListBucket", "s3:GetBucketLocation"], "Resource": ["arn:aws:s3:::app-staging-media"] },
    { "Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], "Resource": ["arn:aws:s3:::app-staging-media/*"] }
  ]
}
```

Check from **`applab`** that staging's key opens staging's bucket, and not the other one:

```bash
read -rp "access key: " K; read -rsp "secret key: " S; echo
curl -s -o /dev/null -w '%{http_code}\n' --aws-sigv4 "aws:amz:gra:s3" --user "$K:$S" https://s3.gra.io.cloud.ovh.net/app-staging-media/   # 200
curl -s -o /dev/null -w '%{http_code}\n' --aws-sigv4 "aws:amz:gra:s3" --user "$K:$S" https://s3.gra.io.cloud.ovh.net/app-demo-media/      # 403
unset K S
```

The pipeline repeats this proof at every deployment (the job `infra:staging`).

> **Cheatsheet — step 7**
> - 👤 **Two S3 users:** `app-staging`, `app-demo`; keep each access key and secret key
> - 🪣 **Two buckets**, each linked to its own user, each user with a policy for its bucket only
> - 📍 **Keep:** the endpoint and the region
> - ✅ **Remember:** `200` on your own bucket, `403` on the other: that is the isolation

---

## Step 8 — Fill GitLab, and register the lab's runner

`bootstrap.py` creates the group, the projects and the CI/CD variables in GitLab. It needs a token of your
administrator account, and the secret keys you collected in Step 7.

**The token.** In GitLab: 📍 **your avatar › Edit profile › Personal access tokens › Add new token**. Name
`applab-setup`, an expiry date a month away, scope **`api`**. Copy the token (`glpat-…`): it is shown once.

**The secrets.** **On `applab`**, in `~/devops-lab`. Each `read` asks for one value without showing it:

```bash
read -rsp "GitLab token: " T; echo
read -rsp "secret key of app-staging: " S1; echo
read -rsp "secret key of app-demo: " S2; echo
cat > .env <<EOF
# Secrets of the lab's sites. Written once on this VM; never commit, never reuse elsewhere.
LAB_ROOT_TOKEN=$T
STAGING_S3_SECRET=$S1
PROD_DEMO_S3_SECRET=$S2
# Not used on OVHcloud; bootstrap.py still reads these two.
MINIO_ROOT_USER=unused
MINIO_ROOT_PASSWORD=not-used-on-ovhcloud
EOF
unset T S1 S2
chmod 600 .env
ssh-keygen -q -t ed25519 -N "" -C "applab-deploy" -f secrets/lab_ssh_key
python3 bootstrap.py
```

`ssh-keygen` makes the key the pipelines will use to log in to every VM. The script invents the passwords of the
databases, keeps them in `.env`, then prints one line per thing it creates, and ends with `Done.` Three of its lines
need a word:

| Line of the output | Meaning here |
| --- | --- |
| `Instance settings` | ⚠️ it sets two things for the **whole** GitLab: public sign-up off, Auto DevOps off by default. Tell the other administrators |
| `secrets/gateway_ca.key or .crt missing…` | expected: the lab's own certificate authority is not needed, pfSense has a real certificate |
| `skipped: the shared MySQL and MinIO are not running yet…` | expected: the dev environment stays on your PC |

What it created: the private group **App Lab** with the projects `back`, `front` and `deploy`; the rule "merge only
when the pipeline is green" on `deploy`; 11 CI/CD variables on `deploy` (📍 **deploy › Settings › CI/CD ›
Variables**) and `DEPLOY_REPO_TOKEN` on the group; and a runner entry with the lab's four tags, whose token is in
`secrets/runner_token`. [Setting up GitLab](../local/BOOTSTRAP.md) explains every line of the script.

**Three variables more.** This layout needs three secrets the script does not know. In GitLab,
📍 **App Lab › deploy › Settings › CI/CD › Variables › Add variable**, three times, each with **Masked** and
**Protected** ticked:

| Key | Value |
| --- | --- |
| `VSPHERE_USER` | the full name of the user `terraform` of Step 6 |
| `VSPHERE_PASSWORD` | its password |
| `GRAFANA_ADMIN_PASSWORD` | a long password you invent: the one of the monitoring's pages |

**The pipelines' user on `applab`.** The monitoring is installed on this VM by a job, which logs in like on any
other VM: as `deploy`, with the key you just made.

```bash
sudo adduser --disabled-password --gecos "" deploy
sudo usermod -aG docker deploy
echo 'deploy ALL=(ALL) NOPASSWD:ALL' | sudo tee /etc/sudoers.d/deploy && sudo chmod 440 /etc/sudoers.d/deploy
sudo install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
sudo install -m 600 -o deploy -g deploy secrets/lab_ssh_key.pub /home/deploy/.ssh/authorized_keys
```

**The runner.** Still on `applab`:

```bash
sudo gitlab-runner register --non-interactive --url https://gitlab.example.com --token "$(cat secrets/runner_token)" --name applab-runner --executor docker --docker-image alpine:3.20 --docker-volumes /var/run/docker.sock:/var/run/docker.sock --docker-pull-policy if-not-present --limit 2
sudo gitlab-runner list
```

In GitLab, 📍 **Admin › CI/CD › Runners** shows it online, with the tags `back-runner`, `front-runner`,
`staging-runner` and `deploy-runner`. Its description says "local PC", because the script was written for the PC:
click the pencil to change it.

> **Cheatsheet — step 8**
> - 🎫 **Token:** an administrator's personal access token, scope `api`
> - 🔐 **`.env` on `applab`:** the token and the two S3 secret keys; then `ssh-keygen`
> - ▶️ **`python3 bootstrap.py`:** group, 4 projects, 12 variables, 1 runner entry; then 3 variables by hand
> - 🏃 **`sudo gitlab-runner register`** with `secrets/runner_token` and the Docker socket

---

## Step 9 — How a VM is born: Terraform, cloud-init, Ansible

You create neither `staging` nor `prod`. Three tools do it, one after the other, each time a job asks. This step
explains them; you run nothing here except its last block.

| Tool | Its question | What it does for a new VM |
| --- | --- | --- |
| **Terraform** | "what must exist?" | clones the template in vSphere, with the size and the address written in git |
| **cloud-init** | "who am I?", asked once, at the first start | creates the user `deploy` with the pipelines' key, sets the fixed address, closes password logins |
| **Ansible** | "what must be installed?" | Docker, the VM's own MySQL, a backup every night, the monitoring agent |

**Terraform** keeps a memory of what it created, its **state**, in GitLab (📍 **deploy › Operate › Terraform
states**): one state for `staging`, one per lab. At every run it compares the description with that memory, shows
the difference (the **plan**), and makes it (**apply**). When nothing changed, it does nothing. A plan that would
destroy a VM is refused: the database is on that VM. New to Terraform? [Terraform for beginners](TERRAFORM.md) starts
from zero and reads `terraform/` line by line ([cheatsheet](TERRAFORM-CHEATSHEET.md)).

**cloud-init** is why you install no Ubuntu: the clone starts, reads the text Terraform gave it, and is ready for
SSH within a minute or two. That text holds no secret: only the **public** half of the key.

**Ansible** then logs in as `deploy` and makes the VM fit for a site. It can run again at every pipeline: a task
that is already true changes nothing.

Because a VM made this way accepts one user and one key, you reach it from `applab`. **On `applab`**, give the two
future VMs a name:

```bash
cat >> ~/.ssh/config <<'EOF'
Host staging
    HostName 10.10.0.20
Host prod
    HostName 10.10.0.30
Host staging prod
    User deploy
    IdentityFile ~/devops-lab/secrets/lab_ssh_key
EOF
chmod 600 ~/.ssh/config
```

After Step 11, `ssh staging` works from `applab`; after Step 12, `ssh prod`.

![The order: the places first, then the pipelines fill them](../diagrams/cloud-02-order.svg)

> **Cheatsheet — step 9**
> - 🧬 **Terraform:** clones the template; its state is in GitLab; a plan that destroys a VM is refused
> - 🌱 **cloud-init:** first start only: the user `deploy`, its key, the fixed address
> - 🤖 **Ansible:** Docker, MySQL, the nightly backup, the agent; safe to run again
> - ✅ **Remember:** from the PC, `ssh applab`; from `applab`, `ssh staging` and `ssh prod`

---

## Step 10 — pfSense becomes the gateway: HAProxy and a certificate

On your PC, the job `gateway:apply` wrote HAProxy's configuration. Here you enter the same routes once, in pfSense's
pages. The words are the ones of [The gateway](../local/GATEWAY.md): a **frontend** receives, a **backend** is where a request
goes.

> 🧪 **Not tested yet.** On 22 December 2026, this step had not been played on a real pfSense. The names of the pages and
> buttons, the condition `not-acme` and the renewal come from pfSense's documentation and from the code of the two
> packages: your version may show slightly different words. If a page differs, trust the page.

**Install two packages.** 📍 **System › Package Manager › Available Packages**: for `haproxy`, then for `acme`,
click **Install**, then **Confirm**, and wait for the end of the installation.

**The backends.** 📍 **Services › HAProxy › Backend › Add**, four times:

| Name | Servers (address, port) | Health check |
| --- | --- | --- |
| `staging` | `front` `10.10.0.20` `3000` | HTTP, URI `/health` |
| `demo` | `front1` … `front4`, all `10.10.0.30`, ports `3000`, `3001`, `3002`, `3003` | HTTP, URI `/health` |
| `grafana` | `ops` `10.10.0.10` `3000` | HTTP, URI `/api/health` |
| `acme` | `local` `127.0.0.1` `8189` | none |

Production runs two copies of its front, on two of the four ports, and a redeployment may move them. The health
check finds the ones that answer; the others show as down, which is normal. It is the lab's "8 places" of
[the scaling guide](../local/SCALING.md), with 4.

**The certificate.** Let's Encrypt proves you own a name by calling `http://<name>/.well-known/acme-challenge/…`.

1. 📍 **Services › Acme Certificates › Account keys › Add**: name `letsencrypt`, server **Let's Encrypt Production**,
   **Generate New Account Key**, **Register ACME Account Key**, Save.
2. 📍 **Services › Acme Certificates › Certificates › Add**: name `applab-sites`; three entries in the domain list,
   `staging.example.com`, `demo.example.com` and `grafana.example.com`, method **Standalone HTTP server**, port `8189`; in the actions
   list, add the shell command `/usr/local/etc/rc.d/haproxy.sh restart`. Save. Do not click **Issue/Renew** yet.

**The frontends.** There are two, both made in 📍 **Services › HAProxy › Frontend › Add**:

| Name | Listens on | Rules |
| --- | --- | --- |
| `http` | WAN address, port `80`, type *http / https (offloading)* | two access control lines: `acme`, *Path starts with:* `/.well-known/acme-challenge/`; `not-acme`, the same with **Not** ticked. Two actions: `Use Backend` `acme` if `acme`; `http-request redirect` with the rule `scheme https code 301` if `not-acme` |
| `https` | WAN address, port `443`, **SSL Offloading** ticked, certificate `applab-sites` | host matches `staging.example.com` → backend `staging`; host matches `demo.example.com` → backend `demo`; host matches `grafana.example.com` **and** the source is the alias `office` → backend `grafana`; tick **Use "forwardfor" option** |

Each rule is an **Access Control List** line (a name and an expression) plus an **Actions** line that uses that name.

⚠️ **Never leave the redirect without its condition `not-acme`.** HAProxy applies the redirects before it chooses a
backend, whatever the order of the lines on the page. Without the condition, Let's Encrypt's call would be sent to HTTPS
too, and would never reach the backend `acme`: no certificate.

The frontend `https` needs the certificate, which does not exist yet: create `http` only for now, then:

1. 📍 **Services › HAProxy › Settings**: tick **Enable HAProxy**, set a **Maximum connections** value (`1000`), give
   the **Internal stats port** a number (`2200`), Save, **Apply Changes**.
2. 📍 **Firewall › Rules › WAN › Add**: Pass, TCP, source *any*, destination **This firewall**, port `80`. Add the
   same for port `443`; for sites your company alone may see, give that second rule the source `office`.
3. 📍 **Services › Acme Certificates › Certificates**: click **Issue/Renew** on `applab-sites`. Let's Encrypt calls port
   80, HAProxy hands the call to port 8189, and the certificate appears in 📍 **System › Certificates**.
4. Create the frontend `https`, Save, **Apply Changes**. In the ACME package's **General settings**, tick **Cron
   Entry**, Save: pfSense checks the certificate every night and renews it by itself, by default when two thirds of its
   life are left (about 60 days of 90).

Open `https://staging.example.com`: the padlock is closed, and the page says **503**. That is right: the door is
ready, and no site is behind it yet. 📍 **Services › HAProxy › Stats** shows the servers of `staging`, `demo` and
`grafana` in red: the two VMs do not exist yet, and the monitoring comes in Step 13.

**No Let's Encrypt?** If the names are not public, import your company's certificate in 📍 **System › Certificates**
and select it in the frontend `https`; skip the backend `acme` and the ACME steps.

> **Cheatsheet — step 10**
> - 📦 **Packages:** `haproxy`, `acme`
> - 🎯 **Backends:** `staging` → `10.10.0.20:3000` · `demo` → `10.10.0.30:3000` to `3003` · `grafana` → `10.10.0.10:3000`
> - 📜 **Certificate:** ACME, standalone on port 8189, reached through the frontend `http`
> - 🚪 **Frontends:** `http` (80: ACME's calls to `acme`, the rest redirected, `not-acme`) and `https` (443: one rule per host name)
> - ✅ **Remember:** `503` with a closed padlock means the gateway is ready and waits for the sites

---

## Step 11 — Fill in `deploy-cloud` and push: the VM `staging` is born

The lab has two deploy repos. `repos/deploy` starts the gateway, the storage and the sites on one local Docker: it
stays the repo of the local lab. `repos/deploy-cloud` is made for this layout; on the company GitLab it is pushed as
the project `deploy`. The repos `back` and `front` are pushed as they are.

| In the repo | In `deploy` | In `deploy-cloud` |
| --- | --- | --- |
| `site.env` (new) | addresses written in several scripts | one file with every address of this installation |
| The servers | a container that behaves like a server | VMs cloned in vSphere by Terraform (`terraform/vm`) |
| The database | one shared MySQL container | a MySQL container on each VM (`compose/mysql`), saved every night (`scripts/db-backup.sh`) |
| The gateway | built by the job `gateway:apply` | removed: pfSense is the gateway |
| Staging | `docker compose` on the local Docker | the same commands, sent to the VM `staging` over SSH (`DOCKER_HOST`) |
| A release | a file you write | proposed by the job `release:record` |
| Monitoring | none | `compose/ops`, installed by the job `ops:apply` |

**Want to read that repo first?** [The deploy-cloud repo: a tour, file by file](DEPLOY.md) opens every folder and
every script, and says what each line does.

**On the PC**, in `devops-lab`. If the folder `repos\deploy-cloud` is missing,
[the patches' page](../../patches/README.md) makes it again from `deploy`. Open two files of `repos\deploy-cloud` in
your editor:

| File | What to write |
| --- | --- |
| `site.env` | every line: your registry (`gitlab.example.com:5050`), the seven `VSPHERE_…` names of Step 6 and `VSPHERE_FOLDER`, `staging.example.com`, `grafana.example.com`, the endpoint, the region, staging's bucket and the two **access keys** of Step 7. Keep the network lines if you use `10.10.0.0/24` |
| `clients/demo/instance.yml` | `host:` your public name of the lab demo; `bucket:` its bucket if you renamed it |

The file `site.env` holds no secret: an access key is a name, like a login. The secrets are in GitLab's variables
since Step 8. Then commit and push, the deploy repo first. `deploy-cloud` has no remote yet: the company GitLab
becomes its `origin`. `back` and `front` keep the local lab as `origin`, and get a second remote, `ovh`:

```powershell
cd repos\deploy-cloud
git add -A
git commit -m "chore: the addresses of this installation"
git remote add origin https://gitlab.example.com/app-lab/deploy.git
git push -u origin --all
cd ..\back
git remote add ovh https://gitlab.example.com/app-lab/back.git
git push ovh --all
cd ..\front
git remote add ovh https://gitlab.example.com/app-lab/front.git
git push ovh --all
```

Git asks for a login once: your GitLab user name, and the **token** of Step 8 as the password.

Follow the pipelines (📍 **App Lab › *repo* › Build › Pipelines**):

| Pipeline | What it does |
| --- | --- |
| `back`, `front` on `dev` | `lint` → `test:unit` → `image:build` pushes `sha-<commit>` to the registry → `image:scan` looks for known faults → `staging:bump` writes that tag into `staging.yml` |
| `deploy` on `main` | `validate` (refuses a `site.env` that still holds an example value) → `prepare` waits for both images → `infra:staging` → `deploy:staging` → `e2e:staging` |

The first `image:build` jobs can take longer than the ten minutes `prepare` waits. If `prepare` turns red with
`image … still missing`, wait for both `image:build` jobs to be green, then click **Retry** on `prepare`.

| Job | What it does, from `applab` | Where |
| --- | --- | --- |
| `infra:staging` | Terraform clones the template into the VM `app-staging` (`Plan: 1 to add`); Ansible waits for it, then installs Docker, MySQL with the database `app_staging`, the nightly backup and the monitoring agent; then proves that staging's S3 key opens staging's bucket only | vSphere, then the VM `staging`, then the S3 storage |
| `deploy:staging` | pulls the two images, runs the migrations, `docker compose up -d`, asks `https://staging.example.com/versions` | the VM `staging`, then through pfSense |
| `e2e:staging` | visits the site like a user: pages, an upload, a download | through pfSense |

The first `infra:staging` takes several minutes: a clone, a first start, the packages. Every later run finds
everything in place and takes about a minute.

![How the jobs reach each place, from the lab's runner](../diagrams/cloud-04-deploy-paths.svg)

**On `applab`**, `ssh staging` now answers. The site's two containers are there, next to the VM's database and its
agent, and `https://staging.example.com` shows the site:

```bash
ssh staging docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

```
NAMES                 STATUS                   PORTS
app-staging-front-1   Up 2 minutes (healthy)   0.0.0.0:3000->3000/tcp
app-staging-back-1    Up 2 minutes (healthy)   80/tcp
app-mysql-mysql-1     Up 6 minutes (healthy)   3306/tcp, 33060/tcp
app-agent-alloy-1     Up 6 minutes
```

> **Cheatsheet — step 11**
> - ✏️ **Two files:** `site.env` (every line) and `clients/demo/instance.yml` (`host:`)
> - ⬆️ **Push** `deploy-cloud`, then `back`, then `front`, to `https://gitlab.example.com/app-lab/…`
> - 🧬 **`infra:staging`:** Terraform clones the VM, Ansible gives it Docker, MySQL, backups and the agent
> - ✅ **Remember:** you created no VM and started no container: the jobs did

---

## Step 12 — Production: a release, then the VM `app-demo` and its site

**The release must exist in the new registry.** `releases/1.0.0.yml` and `1.1.0.yml` name images built by the lab's
GitLab on your PC; the company registry holds only the pair staging runs now. So give **that pair** a name. In the
pipeline of `deploy` whose `e2e:staging` is green (📍 **App Lab › deploy › Build › Pipelines › *#number***, column
`release`), click the job **`release:record`**, then 📍 **Run job with variables**: key `RELEASE`, value `1.2.0`.

The job opens a **merge request** that adds the file `releases/1.2.0.yml`, with the two tags that pipeline deployed
and tested. The link is in the log, on the line `Merge request opened: …`, just above the last one. Open it, wait for
the green `validate`, and click **Merge**. Clicked without `RELEASE`, the job explains what to do, changes nothing and
ends orange.

Now tell the lab to run it. **On the PC**, in `repos\deploy-cloud`:

```powershell
git checkout main
git pull
```

Set `release: 1.2.0` in `clients/demo/instance.yml`, then send it through a merge request:

```powershell
git checkout -b demo-1.2.0
git commit -am "demo: release 1.2.0"
git push -u origin demo-1.2.0
```

Open the link GitLab prints and wait for the green `validate`: the **Merge** button waits for it too. Merge. In the
pipeline that starts on `main`, click ▸ on **`demo:lancer`** (column `prod`). Three jobs follow by themselves:

| Job | What it does, from `applab` | Its guide |
| --- | --- | --- |
| `demo:infra` | Terraform clones the template into the VM `app-demo`, at `10.10.0.30`: `Plan: 1 to add` the first time; later, `No changes` as long as the VM's settings stay the same | [The tour](DEPLOY.md), Step 7 |
| `demo:socle` | Ansible waits for the VM, then installs Docker, MySQL with the database `app_demo`, the nightly backup and the agent | [The tour](DEPLOY.md), Steps 8 and 9 |
| `demo:deployer` | Ansible copies the Compose file, pulls the release, migrates the database (after a backup), starts two fronts and two backs, then asks `https://demo.example.com/versions` | [The tour](DEPLOY.md), Step 13 |

On your PC, the server was a container, `app-demo-vm`. Here it is a real VM, `app-demo`, and `demo:infra` creates it, as
it created the container in the lab. The site on it keeps its name, `app-prod-demo`. **On `applab`**:

```bash
ssh prod sudo docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

```
NAMES                   STATUS                   PORTS
app-prod-demo-front-1   Up 1 minute (healthy)    0.0.0.0:3000->3000/tcp
app-prod-demo-front-2   Up 1 minute (healthy)    0.0.0.0:3001->3000/tcp
app-prod-demo-back-1    Up 1 minute (healthy)    80/tcp
app-prod-demo-back-2    Up 1 minute (healthy)    80/tcp
app-mysql-mysql-1       Up 4 minutes (healthy)   3306/tcp, 33060/tcp
app-agent-alloy-1       Up 4 minutes
```

Open `https://demo.example.com`. In pfSense, 📍 **Services › HAProxy › Stats** shows two green servers in the
backend `demo`, and two red ones: the two places that are free.

**To see before you touch.** Launch `demo:lancer` with the variable `PLAN_SEULEMENT=1`: `demo:infra` shows what
Terraform would do, and nothing is applied.

⚠️ **Then apply from a new pipeline**, not by clicking `demo:lancer` again in the same one. GitLab would run the button
again, but not the three jobs behind it, as they have already passed; and **Retry** keeps the variable
`PLAN_SEULEMENT=1`. So: 📍 **App Lab › deploy › Build › Pipelines › New pipeline**, branch `main`, **New pipeline**, and
click ▸ `demo:lancer` there, without a variable. That pipeline first runs staging's jobs again, with the pair
that `staging.yml` names: normally, nothing changes there.

> **Cheatsheet — step 12**
> - 🏷️ **New registry, new release:** ▸ `release:record` with `RELEASE=1.2.0`, merge its merge request
> - ✏️ **Then:** `release: 1.2.0` in `clients/demo/instance.yml`, a merge request, merge
> - ▶️ **Then:** ▸ `demo:lancer` → `demo:infra` (the VM) → `demo:socle` (Docker, MySQL) → `demo:deployer`
> - 👀 **A look first:** `PLAN_SEULEMENT=1` on ▸ `demo:lancer`; then a **new pipeline** to apply
> - ✅ **Remember:** releases 1.0.0 and 1.1.0 name images this registry never built: do not deploy them here

---

## Step 13 — Monitoring: `ops:apply` and Grafana

Each VM already runs an **agent** (Ansible started it). It pushes two things to `applab`: the VM's numbers (CPU,
memory, disk) and the logs of its containers. Nothing receives them yet. In any pipeline of `deploy` on `main`,
column `ops`, click ▸ **`ops:apply`**.

| It installs on `applab` | Its work |
| --- | --- |
| **Prometheus** | keeps the numbers the agents push, and asks each site every minute whether it answers |
| **Loki** | keeps the logs the agents push |
| **Alertmanager** | receives the alerts Prometheus raises |
| **Grafana** | shows all of it: the only part you open |

The job also writes the list of sites to watch, from `site.env` and `clients/`: a new lab is watched after the next
`ops:apply`, with no list to keep by hand.

Open `https://grafana.example.com` (from your office: Step 10 closed it to everybody else). User `admin`, password
the variable `GRAFANA_ADMIN_PASSWORD` of Step 8. 📍 **Dashboards › App Lab › App Lab: sites and VMs** shows:

| Panel | Reads as |
| --- | --- |
| Sites: do they answer over HTTPS? | one box per site, `UP` in green |
| Certificates: days left | green above 30 days. pfSense renews the certificate when about 60 days are left: below 30, the renewal does not work (Step 10) |
| CPU, memory, disk used, per VM | one line per VM: `app-staging`, `app-demo`, `app-ops` |
| Last nightly backup of each database | `OK` or `FAILED`, per VM; empty until the first night |
| Logs of the containers | every line a container printed; filter with the label `host` |

**The seven alerts** (📍 **Alerting › Alert rules**):

| Alert | Raised when |
| --- | --- |
| `SiteDown` | a site has not answered for 2 minutes |
| `CertificateExpiresSoon` | a certificate has less than 14 days left |
| `HostSilent` | a VM has sent nothing for 5 minutes (not one [the autoscaler](AUTOSCALE-VMS.md) removed) |
| `DiskAlmostFull`, `MemoryAlmostFull` | more than 85 % of a disk, or 90 % of the memory, for 10 minutes |
| `BackupFailed`, `BackupTooOld` | the last nightly backup failed, or none ran for 36 hours |

An alert shows in Grafana, and goes nowhere else yet: nobody is woken up. Sending it by e-mail or to a chat is one
block of `compose/ops/alertmanager/alertmanager.yml`; its password or its address is a secret, kept in a file on
`applab`, not in git.

> **Cheatsheet — step 13**
> - ▶️ **▸ `ops:apply`:** Prometheus, Loki, Alertmanager and Grafana on `applab`
> - 📊 **`https://grafana.example.com`:** user `admin`; the dashboard **App Lab: sites and VMs**
> - 🚨 **Seven alerts:** site down, certificate, silent VM, disk, memory, two for the backups
> - ✅ **Remember:** an alert is shown, not sent: add a receiver to be told

---

## Step 14 — Check, day to day, and keeping it safe

**Every piece in its place:**

| The piece of the lab | Where to look | What you must see |
| --- | --- | --- |
| `app-gateway` | pfSense, 📍 **Services › HAProxy › Stats** | `staging`: 1 green server · `demo`: 2 green, 2 red · `grafana`: 1 green |
| `app-staging` | on `applab`: `ssh staging docker ps` | `app-staging-front-1`, `app-staging-back-1` (healthy) |
| `app-demo-vm` | 📍 **vSphere › VMs and Templates** | the VMs `app-staging` and `app-demo`, powered on |
| `app-prod-demo` | on `applab`: `ssh prod sudo docker ps` | two fronts and two backs (healthy) |
| MySQL | the same two commands | `app-mysql-mysql-1` (healthy) on each VM |
| MinIO | the Control Panel, Object Storage | two buckets; `documents/…` after an upload |

**On the PC**:

| Address | Must show |
| --- | --- |
| https://gitlab.example.com | the group App Lab, green pipelines |
| https://staging.example.com | staging, with the versions of `staging.yml` |
| https://demo.example.com | the lab demo, with the versions of your release |
| https://staging.example.com/documents | an upload works: the row is in MySQL, the file in the bucket |
| https://grafana.example.com | the dashboard, every site `UP` |

And one look from outside: **on the PC**, `Test-NetConnection 203.0.113.4 -Port 3000` must **fail**
(`TcpTestSucceeded : False`). Only pfSense's own ports answer on the public address: 80 and 443 for everybody, and
8443 and 2210 for your office.

**Where things are**, compared with the lab's other guides:

| The guide says | Here |
| --- | --- |
| http://localhost:8929, `localhost:5050` | https://gitlab.example.com, `gitlab.example.com:5050` |
| https://staging.localhost, https://demo.localhost | https://staging.example.com, https://demo.example.com |
| http://localhost:8404, the gateway's status page | pfSense, 📍 **Services › HAProxy › Stats** |
| `docker …` on the PC | on `applab`: `ssh staging docker …`, `ssh prod sudo docker …` |
| `python status.py` | on `applab`, in `~/devops-lab`: `python3 status.py` |
| `docker exec applab-mysql …` | on the VM: `sudo docker exec -it app-mysql-mysql-1 sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot'` |
| `docker exec applab-minio mc …` | the Control Panel, or any S3 client |
| a new lab ([The deploy repo](../local/DEPLOY.md), Step 8) | also: an address for its VM, a bucket and an S3 user, its access key in `site.env`, a route in pfSense, then ▸ `ops:apply` |

**Not carried over.** `autoscale.py` and `loadtest.py` talk to the lab's own gateway container and to its status
page: they were not adapted. The autoscaling of VMs is another program, with [its own guide](AUTOSCALE-VMS.md). The dev stack ([the dev environment](../local/DEV.md)) stays on your PC, with a local lab.

**What is backed up, and what is not:**

| Piece | Kept by | Your part |
| --- | --- | --- |
| The databases | each VM: a dump every night at 02:30 in `/srv/app-mysql/backups/daily/` (7 kept), and one before each migration in `…/pre-migrate/` (5 kept) | ⚠️ they are **on the same VM** as the database: copy them elsewhere, and try one restore |
| The files | the Object Storage | turn on versioning on the buckets if a deleted file must come back |
| The secrets | one copy, in `~/devops-lab/.env` and `secrets/` on `applab` | a second copy in your company's password manager |
| pfSense | nothing | 📍 **Diagnostics › Backup & Restore**: download the configuration after each change |
| `applab` | nothing: the runner and the monitoring can be installed again | a vSphere snapshot before a risky change, deleted afterwards |
| `staging`, `prod` | Terraform can clone them again, **empty** | never accept a plan that replaces a VM (`PROD_REPLACE_VM=1`) before its last backup is somewhere else |

**To restore a database** from a dump, on its VM (as `deploy`, from `applab`: `ssh prod`):

```bash
sudo ls -1t /srv/app-mysql/backups/daily/ | head -3
sudo sh -c 'gzip -dc /srv/app-mysql/backups/daily/<file>.sql.gz | docker exec -i app-mysql-mysql-1 sh -c "MYSQL_PWD=\$MYSQL_ROOT_PASSWORD mysql -uroot \$MYSQL_DATABASE"'
```

**Things that expire.** The token of Step 8: when `python3 status.py` answers `HTTP 401`, or `git push` asks again,
create a new one. The certificate: renewed by pfSense's cron, and watched by the alert `CertificateExpiresSoon`.

**A teammate** gets a GitLab account in the group **App Lab** (📍 **App Lab › Manage › Members**), which is enough
to push and to follow the pipelines. For SSH, add their office address to the alias `office` and their key to
`applab`.

> **Cheatsheet — step 14**
> - 📋 **Check:** pfSense's stats page, `ssh staging docker ps` and `ssh prod sudo docker ps` from `applab`, Grafana
> - 💾 **Backed up for you:** each database, every night, on its own VM · **by you:** a copy elsewhere, pfSense, the secrets
> - ⏳ **Expires:** the setup token, the certificate
> - ✅ **Remember:** a VM now holds its database: rebuilding it empties it

---

## Step 15 — The whole installation on one page

**The order**

1. The vSphere guide is done: GitLab over HTTPS with its registry. The DNS records of the three names are asked for (Step 2).
2. VM `pfsense`: WAN `203.0.113.4`, LAN `10.10.0.1`, pages on 8443, SSH door 2210 (Step 3).
3. VM `applab` on the private network, your key, updates; the template `ubuntu-24.04-cloud` (Step 4).
4. `applab`: Docker, GitLab Runner, the lab's files, the API address (Step 5).
5. A vSphere user for Terraform, pfSense's address allowed in vCenter, seven names (Step 6).
6. Two S3 users, two buckets, two policies; endpoint and region (Step 7).
7. `.env`, `ssh-keygen`, `python3 bootstrap.py`, three variables by hand, the user `deploy` on `applab`, `sudo gitlab-runner register` (Step 8).
8. On `applab`: the names `staging` and `prod` in `~/.ssh/config` (Step 9).
9. pfSense: backends, the certificate, frontends, WAN rules for 80 and 443 (Step 10).
10. `deploy-cloud`: `site.env`, `git push`: the pipeline creates the VM `staging` and deploys `app-staging` (Step 11).
11. ▸ `release:record` with `RELEASE=1.2.0`, `release: 1.2.0`, ▸ `demo:lancer`: the VM `prod` and `app-prod-demo` (Step 12).
12. ▸ `ops:apply`: the monitoring, at `https://grafana.example.com` (Step 13).

**Commands you will use again**

| I want to… | Where | Command |
| --- | --- | --- |
| A shell on a VM | PC, then `applab` | `ssh applab`, then `ssh staging` or `ssh prod` |
| Follow the pipelines | `applab` | `cd ~/devops-lab && python3 status.py --wait` |
| See staging's containers | `applab` | `ssh staging docker ps` |
| See production's containers | `applab` | `ssh prod sudo docker ps` |
| Read a site's log | `applab`, or Grafana | `ssh staging docker logs --tail 50 app-staging-back-1` |
| See which servers answer | pfSense | 📍 **Services › HAProxy › Stats** |
| See the backups of a database | `applab` | `ssh prod sudo ls -lh /srv/app-mysql/backups/daily/` |
| Make a backup now | `applab` | `ssh prod sudo /usr/local/lib/app-lab/db-backup.sh daily` |
| See the runner | `applab` | `sudo gitlab-runner list` |
| Free old images | `applab` | `docker image prune -af --filter "until=168h"`; on the two others, the same after `ssh staging` or `ssh prod sudo` |

> **Cheatsheet — the three rules of the lab's sites on OVHcloud**
> - 🚪 **One door:** pfSense; every VM is behind it, on a private network
> - 🧩 **One place per piece:** a VM per environment with its own database, the files in a storage, the jobs and the monitoring on a VM of their own
> - ✅ **Remember:** you build the gateway and one VM; the pipelines create the rest, every time the same way

---

## Scaling: who decides the number of copies

You do: `replicas` in `clients/demo/instance.yml` says how many copies of the front and of the back `demo:deployer`
starts, and nothing changes it by itself. More copies on the one VM `prod` share its CPU and memory; more power means
more VMs. [Scaling on vSphere: more VMs for one site](SCALE-VMS.md) gives production three VMs behind the same
pfSense backend, with the keys `vms`, `min_vms`, `max_vms` and `vm_ips`. Then
[Autoscaling on vSphere](AUTOSCALE-VMS.md) lets a scheduled pipeline change the number of VMs with the load, only in a lab
that says `autoscale: on`. Both are written, and not yet run on a real vSphere.

---

## Words

| Word | Meaning |
| --- | --- |
| pfSense | A free firewall system: it filters what comes in and goes out, and here it also runs HAProxy |
| WAN / LAN | pfSense's two sides: the internet (public address) and your private network |
| NAT, port forward | Rewriting an address on the way: pfSense hides the VMs when they go out, and leads one public port to one VM |
| Alias | A name for a list of addresses in pfSense, here `office`, used in rules |
| Frontend / backend | In HAProxy: what receives the visitors / where their requests are sent |
| Health check | A request HAProxy sends to each server every few seconds; a server that fails gets no visitor |
| ACME, Let's Encrypt | The protocol, and a free authority, that give and renew HTTPS certificates |
| vCenter | The server behind the vSphere Client: Terraform gives it orders |
| Template, clone | A VM kept as a model, never started; a copy of it that becomes a real VM |
| Cloud image, cloud-init | A disk with a system already installed; the program in it that sets the VM up at its first start |
| State, plan, apply | Terraform's memory of what it created; what it would change; making the change |
| S3 user, access key, secret key | An identity of the storage: the access key is its name, the secret key its password |
| `site.env` | The file of `deploy-cloud` that holds every address of this installation |
| `DOCKER_HOST` | A setting that makes the `docker` command talk to another machine's Docker, here over SSH |
| Docker socket | The file `/var/run/docker.sock`: whoever can write to it gives orders to Docker |
| Agent | A small program on each VM that sends its numbers and its logs to the monitoring |
| Prometheus, Loki, Grafana | They keep the numbers, keep the logs, and show both |
| Alert | A rule on the numbers that becomes true: a site down, a disk almost full |

---

## Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| pfSense's pages do not open | No WAN rule for your address yet, or the port moved | Console, **8) Shell**: `easyrule pass wan tcp <office IP> 203.0.113.4 8443` (443 before Step 3's change) |
| `applab` has no internet | Wrong gateway or DNS in the VM, or the adapter is not on the private port group | Gateway and DNS `10.10.0.1`; vSphere › Edit Settings › Network adapter |
| `ssh applab`: `Connection timed out` | Your address is not in the alias `office`, or the port forward is missing | 📍 Firewall › Aliases, Firewall › NAT › Port Forward (Step 3) |
| `bootstrap.py`: `URLError … refused` | The script still calls `127.0.0.1:8929` | The `sed` of Step 5 |
| `bootstrap.py`: `HTTP 401` or `403` | A wrong or expired token, or one of an account that is not an administrator | A new token with scope `api` (Step 8) |
| `bootstrap.py` stops on `MINIO_ROOT_PASSWORD` | GitLab refuses a masked variable shorter than 8 characters | Keep the value of Step 8: `not-used-on-ovhcloud` |
| `curl` to GitLab times out from `applab` | GitLab's firewall is closed to pfSense's address | The two `ufw allow from 203.0.113.4` lines of Step 5 |
| `validate` fails: `an example value is left` | `site.env` or `instance.yml` still holds `example.com`, `xxxxxxxx` or `replace-with` | Fill in the two files of Step 11 |
| `prepare` fails: `image … still missing after 600s` | The first `image:build` was slow | Wait for both `image:build` jobs, then **Retry** on `prepare` |
| A job fails at once: `variable VSPHERE_USER missing` | The three variables of Step 8 were not added, or are not **Protected** while `main` is | 📍 deploy › Settings › CI/CD › Variables |
| `infra:staging`: Terraform times out on `pcc-…` | vCenter does not accept pfSense's address | Step 6, **Security** |
| `infra:staging`: `… not found` with a name in the message | A `VSPHERE_…` line of `site.env` does not match vSphere, letter for letter | The table of Step 6 |
| `infra:staging`: `Cannot complete login` | A wrong `VSPHERE_USER` (it needs its full name) or `VSPHERE_PASSWORD` | The two variables in GitLab |
| The VM exists, but Ansible waits 5 minutes and fails on SSH | cloud-init did not run: the template was started once before it was converted, or its vApp properties are missing | Delete the VM and the template; deploy the cloud image again (Step 4); then a new pipeline on `main` |
| `infra:staging`: the staging key gets `403` on its own bucket | The access key in `site.env` and the secret key in GitLab belong to two users, or the policy names another bucket | Step 7; `STAGING_S3_ACCESS_KEY` in `site.env`, `STAGING_S3_SECRET` in GitLab |
| `deploy:staging` fails at `4/4 check`, containers healthy | pfSense has no route for the name, the DNS record is missing, or the certificate is not issued | Step 10; `curl -I https://staging.example.com` from `applab` |
| A job refuses: `This plan destroys or replaces the VM` | A value that cannot change on a living VM was changed (its name, its template) | Put the value back; or save the database elsewhere first, then a new pipeline on `main` and `demo:lancer` with `PROD_REPLACE_VM=1` |
| `release:record` ends orange and did nothing | It was clicked without the variable `RELEASE` | **Run job with variables**: `RELEASE` = `1.2.0` |
| `demo:deployer` fails on the pull: `manifest unknown` | The release names images the company registry never built | A release from staging's pair (Step 12) |
| `https://demo.example.com` answers `503` | No server of the backend `demo` passes its health check | pfSense's stats page; `ssh prod sudo docker ps`; the ports `3000` to `3003` in the backend |
| `ops:apply` fails on SSH to `10.10.0.10` | The user `deploy` is missing on `applab` | The last block of Step 8 |
| Grafana opens, the VM panels are empty | The agents cannot reach `applab` on ports 9090 and 3100 (a firewall on `applab`) | `sudo ufw status` on `applab`; allow `10.10.0.0/24` to those two ports |
| **Issue/Renew** fails in the ACME page | A DNS record is missing, port 80 is closed on WAN, or the frontend `http` does not send the challenge to the backend `acme`: often a redirect without its condition `not-acme` | `nslookup staging.example.com`; the WAN rule for port 80; the two rules of the frontend `http` (Step 10) |

---

## In a real project

This layout follows a real production repo: servers made by Terraform, a database and its backups on each server, a
recorded release, monitoring. What a company adds is mostly **spares, and what a lab can do without**.

| In this guide | In a real project on OVHcloud | Why |
| --- | --- | --- |
| The backups stay on the VM | Each dump is encrypted and copied to a bucket, and a restore is rehearsed | A VM that is lost must not take its backups with it |
| The buckets and S3 users are created in the Control Panel | Terraform's `ovh` provider creates them, with the DNS records | Same rule for everything: described in git, created by the pipeline |
| Alerts are shown in Grafana | Alertmanager sends them by e-mail or to a chat, with someone on call | You hear about a problem before the visitors do |
| pfSense is configured in its pages | Its configuration is saved and versioned; often two pfSense in a pair, or OVHcloud's Load Balancer | One gateway alone stops every site when it stops |
| One runner on `applab` does everything | A runner on the staging VM for staging, and a protected runner for production | A job of another branch never reaches production |
| One network for staging and production | A network for each, with its own gateway | Staging can never reach production's machines |
| One VM for production, two copies of each service on it | Several VMs per site, in the gateway's backend | A VM can stop, or be updated, without closing the site |
| The lab's runner is offered to the whole GitLab | A group runner of App Lab only | A job of another project never gets the Docker socket |
| A new lab starts empty | A job loads its data: an empty set, or a migration from the old system | A real client arrives with its history |

The ideas you practised do not change: images built once and pinned by tag, a release file that never changes,
Terraform for what exists, Ansible for what runs on it, a database and a bucket per environment with a user of their
own, and a person who clicks before production changes.

![What this guide leaves out, and a real project adds](../diagrams/cloud-05-real-project.svg)
