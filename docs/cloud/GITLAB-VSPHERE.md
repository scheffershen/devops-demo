# A company GitLab on VMware vSphere

**English** · [中文](GITLAB-VSPHERE.zh.md) · Back to [the tutorial](../local/TUTORIAL.md)

The lab runs GitLab and its runner in two containers on your PC ([the lab's engine](../local/COMPOSE.md)). A company runs
them on servers of their own, reachable by the whole team, backed up every night. This guide builds that, step by
step, on **VMware vSphere**, hosted by a provider or run by your own IT team, where you create virtual machines
(VMs) as if the servers were yours. At the end you have two VMs, one for GitLab and one for its runner, a first
pipeline that runs, nightly backups, and a list of what to check before you let the team in. You need no vSphere
background, and only the Linux of the lab: a terminal, `ssh`, a text editor. If words like *datastore* or *port
group* are new, read [VMware vSphere for beginners](VSPHERE.md) first.

| You build | What it is | Where |
| --- | --- | --- |
| VM `gitlab` | GitLab itself: git, the web pages, CI/CD, the image registry, its database | Ubuntu Server 24.04, the GitLab Linux package |
| VM `runner` | The machine that runs the pipeline jobs, each one in a fresh container | Ubuntu Server 24.04, Docker, GitLab Runner |
| A DNS name | `gitlab.example.com`, the address everyone types | your company's DNS |
| A certificate | HTTPS for the web pages, `git` and the registry | Let's Encrypt, or your company's |
| Backups | A copy of everything, every night, kept away from the VM | `gitlab-backup`, plus the two secret files |

![What you build: two VMs on vSphere, and who reaches them](../diagrams/vs-01-what-you-build.svg)

**How to read this guide.** Follow the moving dots along the arrows. In the HTTPS diagram, the two rows show
alternative ways to get a certificate. Diagrams use the colours of the tutorial (yellow: you and the team, grey: GitLab and the
runner, blue: vSphere and the network, green: something stored, red: danger). The lab cannot show your vSphere, so this
guide has no screenshots: a **📍 path** names each page and menu, as they are written on screen. Commands run on the
VM, as a user with `sudo`, unless the step says otherwise. Each step ends with a **cheatsheet** box; Step 17 gathers
them on one page.

**Words used on every page.** Replace them with yours from the start:

| In this guide | Yours | Example |
| --- | --- | --- |
| `gitlab.example.com` | The GitLab address | `gitlab.mycompany.com` |
| `203.0.113.0/28` | The public IP block you were given | from your provider or your network team |
| `203.0.113.2`, `203.0.113.3` | The addresses of the two VMs, taken from that block | |
| `203.0.113.14` | The block's gateway | read it from the block itself (Step 7) |
| `admin` | Your Linux user on the VMs | |

---

## Step 1 — From the lab to a company GitLab

The ideas are the ones of the lab. What changes is **who** uses it, so everything that was "fine on my PC" has to
become reliable, private and recoverable.

| | The lab | A company GitLab |
| --- | --- | --- |
| Where GitLab runs | a container, `gitlab/gitlab-ce`, in `compose.yml` | a VM of its own, with the **Linux package** (the "Omnibus") |
| Its address | http://localhost:8929, this PC only | https://gitlab.example.com, for the team |
| HTTPS | none: `localhost` is trusted | a real certificate, mandatory |
| The runner | a container that uses your PC's Docker | a VM of its own: jobs run code, never next to GitLab |
| Accounts | `root`, nobody else | one account per person, two-factor login, no public sign-up |
| Backups | none: `docker compose down -v` and it is gone | every night, copied off the VM, restore tested |
| Upgrades | change one line, `up -d` | planned, after a snapshot, along GitLab's upgrade path |

Why the Linux package and not the container of the lab? Both work. The package is what GitLab documents first for a
single server, it upgrades with `apt`, and a newcomer does not have to learn Docker volumes on a server that must
never lose them. The runner, on the other hand, is built around Docker: each job gets a fresh container.

> **Cheatsheet — step 1**
> - 🏢 **Two VMs:** `gitlab` (the Linux package) and `runner` (Docker + GitLab Runner)
> - 🔒 **New duties:** HTTPS, real accounts, backups, planned upgrades
> - ✅ **Remember:** never run jobs on the GitLab VM: a job runs whatever code was pushed

---

## Step 2 — The plan: sizes, names, addresses

Write the plan down before you click anything. A small team (up to about 50 people) starts well with:

| VM | vCPU | Memory | Disks | Network |
| --- | --- | --- | --- | --- |
| `gitlab` | 4 | 8 GB (16 GB is more comfortable) | 50 GB for the system, **plus** 200 GB for the data (`/var/opt/gitlab`) | one public address, `203.0.113.2` |
| `runner` | 4 | 8 GB | 100 GB (images and caches of the jobs) | one public address, `203.0.113.3` |

These are starting points, not rules: GitLab publishes its own [requirements](https://docs.gitlab.com/install/requirements/),
and vSphere lets you add CPU, memory or disk later. The **separate data disk** is the one choice that is hard to
change afterwards: with it, the data can grow, be backed up and be moved without touching the system.

| Name | Points to | Used by |
| --- | --- | --- |
| `gitlab.example.com` | `203.0.113.2` | the team's browsers, `git clone`, `docker login gitlab.example.com:5050`, the runner |

Ask your DNS administrator for this record now: it takes time to spread, and Step 10 needs it.

![The build, in order: from the plan to the first pipeline](../diagrams/vs-02-install-order.svg)

> **Cheatsheet — step 2**
> - 📏 **gitlab:** 4 vCPU, 8–16 GB, a 50 GB system disk + a 200 GB data disk
> - 📏 **runner:** 4 vCPU, 8 GB, 100 GB
> - 🌐 **DNS:** `gitlab.example.com` → the GitLab VM's address, asked for today
> - ✅ **Remember:** the data disk is the choice to get right first

---

## Step 3 — Get into vSphere

vSphere is reached in a browser. Whoever runs it (a hosting provider, or your IT team) gives you its address and a
user.

1. Get the **vSphere address**, of the form `https://vcenter.example.com/ui`, and a **user of your own**: one per
   person, never a shared one, with only the rights you need. On a hosted vSphere they come from the provider's
   console; on your own, from 📍 **Administration › Single Sign On › Users and Groups**.
2. Access is often **restricted by IP address**. Have the public address of your office (or of your VPN)
   authorised: in the provider's console, or in the firewall in front of vCenter. Without it, the vSphere page does
   not even open.
3. Open the vSphere address and log in with your user.

What you see is the **vSphere Client**. On the left, four views: **Hosts and Clusters**, **VMs and Templates**,
**Storage**, **Networking**. Your datacentre is in each of them, with its cluster, its hosts, its datastores (the
disks) and its networks.

> **Cheatsheet — step 3**
> - 🔑 **Address and user:** from your provider or your IT team; one user per person
> - 🛡️ **Allowed addresses:** authorise your office's or VPN's IP, or the page will not open
> - ✅ **Remember:** one vSphere user per person, with only the rights they need

---

## Step 4 — Put the Ubuntu ISO on a datastore

A new VM installs from an ISO image, which vSphere reads from a datastore.

1. Download **Ubuntu Server 24.04 LTS** (the `live-server-amd64.iso` file) from
   [ubuntu.com/download/server](https://ubuntu.com/download/server), and check its SHA-256 against the one the page
   gives.
2. In vSphere: 📍 **Storage › your datastore › Files**. Create a folder `iso`, open it, click **Upload Files** and
   choose the ISO. It takes a few minutes.

> **Cheatsheet — step 4**
> - 💿 **ISO:** Ubuntu Server 24.04 LTS, checksum verified
> - 📁 **Upload:** Storage › datastore › Files › `iso/` › Upload Files
> - ✅ **Remember:** an LTS release: five years of security updates

---

## Step 5 — Create the GitLab VM

📍 **Hosts and Clusters › right-click your cluster › New Virtual Machine**. The wizard has eight pages:

| Page | Choose |
| --- | --- |
| 1 Select a creation type | **Create a new virtual machine** |
| 2 Select a name and folder | `gitlab`; a folder of your own, for example `devops` |
| 3 Select a compute resource | your cluster |
| 4 Select storage | your datastore |
| 5 Select compatibility | the newest offered |
| 6 Select a guest OS | Linux, **Ubuntu Linux (64-bit)** |
| 7 Customize hardware | below |
| 8 Ready to complete | check, then **Finish** |

On page 7:

| Setting | Value |
| --- | --- |
| CPU | 4 |
| Memory | 8 GB (or 16) |
| New Hard disk | 50 GB, **Thin Provision** |
| Add New Device › Hard Disk | 200 GB, Thin Provision: the data disk |
| New Network | **VMNetwork**, **Connect At Power On** ticked |
| New CD/DVD Drive | **Datastore ISO File** › `iso/ubuntu-24.04…-live-server-amd64.iso`, **Connect At Power On** ticked |

**VMNetwork** is, in this guide, the port group that carries your public IP block: a VM gets a public address only
on it. Yours may have another name; ask whoever gave you the block. *Thin
provision* means the disk takes on the datastore only the space really written.

> **Cheatsheet — step 5**
> - 🖥️ **New VM:** 4 vCPU, 8 GB, 50 GB + 200 GB thin, guest Ubuntu Linux (64-bit)
> - 🌐 **Network:** VMNetwork, connected at power on
> - 💿 **CD/DVD:** the ISO from the datastore, connected at power on
> - ✅ **Remember:** no VMNetwork, no public address

---

## Step 6 — Install Ubuntu Server

Select the VM, **Power On**, then **Launch Web Console**. The installer runs in the console; move with the arrow keys
and Tab, confirm with Enter.

| Screen | Choose |
| --- | --- |
| Language, keyboard | yours |
| Type of installation | **Ubuntu Server** (not minimized) |
| Network | the adapter (`ens192`) › **Edit IPv4** › **Manual**: below |
| Proxy, mirror | leave as proposed |
| Storage | **Use an entire disk**: the **50 GB** one, with LVM. Leave the 200 GB disk alone |
| Profile | your name, server name `gitlab`, user `admin`, a strong password |
| Ubuntu Pro | skip for now |
| SSH | **Install OpenSSH server** ticked; import your public key if it is on GitHub or Launchpad |
| Featured snaps | none |

The manual IPv4 settings, from your block (Step 7 says where each value comes from):

| Field | Value |
| --- | --- |
| Subnet | `203.0.113.0/28` |
| Address | `203.0.113.2` |
| Gateway | `203.0.113.14` |
| Name servers | your company's DNS, or your provider's |

At the end, **Reboot Now**. When the console asks, remove the ISO: 📍 **VM › Edit Settings › CD/DVD drive 1 ›
Client Device**, then press Enter. Log in once in the console, then from your PC:

```bash
ssh admin@203.0.113.2
sudo apt update && sudo apt full-upgrade -y
sudo reboot
```

`open-vm-tools`, which lets vSphere see the VM's address and shut it down cleanly, comes with Ubuntu Server: vSphere
shows the address in the VM's **Summary** after the reboot.

> **Cheatsheet — step 6**
> - 🧭 **Installer:** Ubuntu Server, manual IPv4, the 50 GB disk only, OpenSSH server
> - 🔁 **After:** remove the ISO, `ssh admin@…`, `apt full-upgrade`, reboot
> - ✅ **Remember:** the 200 GB disk is prepared in Step 8, not by the installer

---

## Step 7 — The public address: which one, and how the network learns it

A public IP block is not entirely yours to use: **some of its addresses are reserved** for the routers, the gateway
and the broadcast address. Which ones depends on the block, so do not guess: whoever gave you the block (your
provider, often in its console or in a vSphere plugin of its own, or your network team) lists the free addresses and
the gateway. Take free addresses for the VMs, and the gateway from there.

Then make the router learn that the address is used, from the VM:

```bash
ip -brief address                     # the adapter (ens192) and its address
sudo apt install -y iputils-arping
sudo arping -c 4 -I ens192 203.0.113.14   # the gateway answers: the address is announced
ping -c 3 1.1.1.1                     # the internet answers
```

If nothing answers: in 📍 **VM › Edit Settings**, the network adapter must be on **VMNetwork** and **Connected**.
A VM on another port group (a VLAN, `LocalPortGroup`) has no public route.

When `getent hosts gitlab.example.com` (on the VM or your PC) shows `203.0.113.2`, the DNS record is live.

> **Cheatsheet — step 7**
> - 🔎 **Free addresses and the gateway:** from whoever gave you the block
> - 📣 **Announce it:** `sudo arping -c 4 -I ens192 <gateway>`
> - ✅ **Remember:** no answer? The adapter is not on VMNetwork, or not connected

---

## Step 8 — The data disk and the firewall

GitLab keeps everything (repos, database, registry, uploads, backups) in **`/var/opt/gitlab`**. Mount the 200 GB disk
there **before** installing GitLab:

```bash
lsblk                                  # the empty 200 GB disk, usually sdb
sudo mkfs.ext4 -L gitlab-data /dev/sdb
sudo mkdir -p /var/opt/gitlab
echo 'LABEL=gitlab-data /var/opt/gitlab ext4 defaults 0 2' | sudo tee -a /etc/fstab
sudo mount -a
df -h /var/opt/gitlab                  # 196G, mounted
```

Then let only three ports in: SSH, HTTP (for the certificate and the redirect to HTTPS) and HTTPS, plus the
registry's port:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 5050/tcp
sudo ufw enable
sudo ufw status
```

A GitLab for the company only should not answer the whole internet. **Later**, once GitLab and its runner work
(Step 13), narrow ports 443 and 5050 to three kinds of addresses: your office's, your VPN's, **and the runner's**
(`203.0.113.3`). The runner calls GitLab too: without its address, every job stops. Add the new rules before you
delete the wide ones:

```bash
for ip in <office IP> <VPN IP> 203.0.113.3; do
  sudo ufw allow from $ip to any port 443 proto tcp
  sudo ufw allow from $ip to any port 5050 proto tcp
done
sudo ufw delete allow 80/tcp
sudo ufw delete allow 443/tcp
sudo ufw delete allow 5050/tcp
```

⚠️ **First, change the certificate.** Let's Encrypt renews its certificate by a check from the internet, and these
rules shut it out: some weeks later the certificate expires. Put your company's certificate in place before you
narrow (Step 10, the private VM). If you keep Let's Encrypt, leave ports 80 and 443 open to everyone.

The runner must then trust your company's certificate authority. Copy the authority's file to the runner VM, and there:

```bash
sudo cp company-ca.crt /usr/local/share/ca-certificates/
sudo update-ca-certificates
sudo systemctl restart docker gitlab-runner
```

The `OpenSSH` rule stays: SSH is protected by the keys (Step 16). Or put the VMs behind your company's VPN or
firewall and keep no public address at all (see "In a real project").

> **Cheatsheet — step 8**
> - 💾 **Data disk:** `mkfs.ext4 -L gitlab-data`, `/etc/fstab`, mounted on `/var/opt/gitlab` before GitLab
> - 🧱 **Firewall:** `ufw` allows 22, 80, 443, 5050, nothing else
> - ✅ **Remember:** later, narrow 443 and 5050 to the office, the VPN **and the runner**, with the company's certificate

---

## Step 9 — Install GitLab

GitLab publishes its own `apt` repository. Add it, then install with the address set in one go:

```bash
sudo apt install -y curl ca-certificates tzdata perl
curl -fsSL https://packages.gitlab.com/install/repositories/gitlab/gitlab-ee/script.deb.sh | sudo bash
sudo EXTERNAL_URL="https://gitlab.example.com" apt install -y gitlab-ee
sudo apt-mark hold gitlab-ee
```

- **`gitlab-ee`**, the Enterprise Edition, runs without a licence with exactly the free features of `gitlab-ce`, and
  later becomes a paid tier without a reinstall. GitLab recommends it; `gitlab-ce` works the same way if your company
  prefers it.
- **`EXTERNAL_URL`** is the address GitLab gives in its links. Starting with `https://`, it also tells GitLab to get
  a Let's Encrypt certificate for that name (Step 10).
- **`apt-mark hold`** stops `apt upgrade` from moving GitLab to a new version on its own: GitLab must be upgraded
  along its upgrade path, on a day you choose (Step 15).

The install takes several minutes and ends with `gitlab Reconfigured!`. Check that everything runs:

```bash
sudo gitlab-ctl status                 # every service: run
```

> **Cheatsheet — step 9**
> - 📦 **Repo:** `packages.gitlab.com` script, then `EXTERNAL_URL="https://…" apt install gitlab-ee`
> - 📌 **Hold:** `apt-mark hold gitlab-ee`: upgrades only on purpose
> - 🔎 **Check:** `sudo gitlab-ctl status`
> - ✅ **Remember:** the settings live in `/etc/gitlab/gitlab.rb`; after each change, `sudo gitlab-ctl reconfigure`

---

## Step 10 — HTTPS

There are two ways, depending on who can reach the VM.

**The VM is reachable from the internet on port 80** (Step 8): nothing to do. With an `https://` address, the
install asked Let's Encrypt for a certificate, and GitLab renews it by itself. If DNS was not ready at install time,
fix it, then run `sudo gitlab-ctl reconfigure` again.

**The VM is private** (only your VPN reaches it): Let's Encrypt cannot check it. Use a certificate from your company,
for the name `gitlab.example.com`:

```bash
sudo mkdir -p /etc/gitlab/ssl && sudo chmod 755 /etc/gitlab/ssl
sudo cp gitlab.example.com.crt gitlab.example.com.key /etc/gitlab/ssl/
```

and in `/etc/gitlab/gitlab.rb` (`sudo nano /etc/gitlab/gitlab.rb`):

```ruby
external_url 'https://gitlab.example.com'
letsencrypt['enable'] = false
```

The registry, on the same name and port 5050, uses the same certificate. One line turns it on, in either case:

```ruby
registry_external_url 'https://gitlab.example.com:5050'
```

```bash
sudo gitlab-ctl reconfigure
```

Open https://gitlab.example.com: the padlock is closed, and the sign-in page shows.

![HTTPS: two ways to get a certificate](../diagrams/vs-03-https.svg)

> **Cheatsheet — step 10**
> - 🌍 **Public VM:** `https://` in `EXTERNAL_URL` = Let's Encrypt, renewed by GitLab while ports 80 and 443 stay open
> - 🏢 **Private VM:** company certificate in `/etc/gitlab/ssl/`, `letsencrypt['enable'] = false`
> - 📦 **Registry:** `registry_external_url 'https://gitlab.example.com:5050'`
> - ✅ **Remember:** each change of `gitlab.rb` needs `sudo gitlab-ctl reconfigure`

---

## Step 11 — First sign-in, and the company settings

The install made a random password for `root`:

```bash
sudo cat /etc/gitlab/initial_root_password
```

The file is **deleted after 24 hours**. Sign in as `root`, then right away:

1. **Change root's password**: 📍 your avatar › **Edit profile** › **Password**. Keep it in the company's password
   manager.
2. **Turn off public sign-up**: 📍 **Admin › Settings › General › New user account restrictions**, untick
   **Allow new user accounts**, then **Save changes**. Do it at once: the site is public. (Older versions call them
   **Sign-up restrictions** and **Sign-up enabled**.) GitLab shows a warning banner until you do.
3. **Require two-factor login**: 📍 **Admin › Settings › General › Sign-in restrictions**, tick **Enforce two-factor
   authentication**.
4. **Create your own account** (📍 **Admin › Users › New user**), make it an administrator, and use it instead of
   `root` from now on. Each colleague gets an account of their own.
5. **Create the group** of your company and its projects, as `bootstrap.py` did in the lab
   ([Setting up GitLab](../local/BOOTSTRAP.md)).

So that GitLab can send mail (sign-up confirmations, password resets, failed pipelines), give it your company's SMTP
server in `gitlab.rb` (`gitlab_rails['smtp_enable'] = true` and the `smtp_*` lines of GitLab's documentation), then
reconfigure.

> **Cheatsheet — step 11**
> - 🔑 **First password:** `/etc/gitlab/initial_root_password`, gone after 24 h
> - 🚫 **Sign-up off**, 🔐 **2FA enforced**, 👤 **one account per person**
> - ✉️ **Mail:** your SMTP server in `gitlab.rb`
> - ✅ **Remember:** use `root` only for emergencies

---

## Step 12 — The runner VM

Create the second VM as in Steps 5 to 7, with the runner's sizes (4 vCPU, 8 GB, one 100 GB disk), the name `runner`
and the address `203.0.113.3`. Faster: 📍 **right-click `gitlab` › Clone › Clone to Template** before GitLab is
installed, then **New VM from This Template**. A cloned VM needs its own name and address:
`sudo hostnamectl set-hostname runner` and the address in `/etc/netplan/50-cloud-init.yaml`, then `sudo netplan apply`.

On the runner VM, install **Docker** from Docker's own repository:

```bash
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin
sudo docker run --rm hello-world
```

Then **GitLab Runner**, from GitLab's repository:

```bash
curl -fsSL https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh | sudo bash
sudo apt install -y gitlab-runner
gitlab-runner --version
```

Keep the runner close to GitLab's version, as in the lab ([the lab's engine](../local/COMPOSE.md), Step 5). The runner needs
no inbound port: it calls GitLab, never the other way round, so its firewall allows SSH only
(`sudo ufw allow OpenSSH && sudo ufw enable`).

> **Cheatsheet — step 12**
> - 🖥️ **VM runner:** 4 vCPU, 8 GB, 100 GB, VMNetwork, its own address
> - 🐳 **Docker:** from `download.docker.com`, checked with `hello-world`
> - 🏃 **GitLab Runner:** from `packages.gitlab.com`, version close to GitLab's
> - ✅ **Remember:** the runner calls GitLab; it needs no open port

---

## Step 13 — Register the runner

A runner is made of two halves, as in the lab ([Setting up GitLab](../local/BOOTSTRAP.md), Step 10): an entry in GitLab, then
the runner program registered with that entry's token.

1. In GitLab: 📍 **Admin › CI/CD › Runners › Create instance runner**. Give it tags (for example `docker`), decide
   whether it may **Run untagged jobs**, then **Create runner**. GitLab shows a token starting with `glrt-`, once.
2. On the runner VM:

```bash
sudo gitlab-runner register --url https://gitlab.example.com --token glrt-…
```

It asks four questions: the URL (Enter keeps it), a name (`runner`), the **executor**: `docker`, and the default
image: `alpine:3.20`. Back in GitLab, the runner shows a green dot: **online**.

The settings are in `/etc/gitlab-runner/config.toml`. Two lines worth changing:

```toml
concurrent = 4          # how many jobs at once; about one per vCPU
[[runners]]
  [runners.docker]
    privileged = false  # keep false unless a job really needs Docker-in-Docker
```

`sudo gitlab-runner restart` after a change. To build images in a job, the lab hands the job the Docker socket;
on a shared runner prefer a builder that needs neither the socket nor `privileged` (for example BuildKit
rootless or Kaniko), because whoever holds the socket controls the whole VM.

![A runner, two halves: the entry in GitLab and the program on the VM](../diagrams/vs-04-runner.svg)

> **Cheatsheet — step 13**
> - 🧩 **Entry:** Admin › CI/CD › Runners › Create instance runner → token `glrt-…`, shown once
> - 🔗 **Register:** `sudo gitlab-runner register --url https://gitlab.example.com --token glrt-…`, executor `docker`
> - ⚙️ **config.toml:** `concurrent`, `privileged = false`
> - ✅ **Remember:** never give jobs the Docker socket on a runner the whole company shares

---

## Step 14 — Prove it: the first pipeline

Create a project `hello`, and in it a file `.gitlab-ci.yml`:

```yaml
hello:
  tags: [docker]
  script:
    - echo "Hello from $CI_RUNNER_DESCRIPTION"
    - cat /etc/os-release | head -2
```

Commit it in the web editor. 📍 **hello › Build › Pipelines**: the pipeline turns green within a minute, and the job's
log shows the runner's name and the Alpine image. Then from your PC:

```bash
git clone https://gitlab.example.com/<group>/hello.git
docker login gitlab.example.com:5050
```

Both ask for your GitLab login (with two-factor login on, use a personal access token as the password). When the
clone, the pipeline and the registry login work, the server is ready for real projects.

> **Cheatsheet — step 14**
> - 🧪 **Test job:** `tags: [docker]`, two `echo`s, green within a minute
> - 🔁 **From your PC:** `git clone https://…`, `docker login gitlab.example.com:5050`
> - ✅ **Remember:** with 2FA, git and docker take a personal access token, not your password

---

## Step 15 — Backups and upgrades

**A backup** is the one thing the lab never had. GitLab makes it with one command:

```bash
sudo gitlab-backup create
ls /var/opt/gitlab/backups              # <timestamp>_gitlab_backup.tar
```

It holds the repos, the database, the uploads and the registry. It does **not** hold two files that you need to
restore it: **`/etc/gitlab/gitlab-secrets.json`** (without it, every CI/CD variable and two-factor setting is
unreadable) and **`/etc/gitlab/gitlab.rb`**. Copy them apart, and keep them apart from the backups.

Every night, with `sudo crontab -e`:

```cron
0 2 * * * /opt/gitlab/bin/gitlab-backup create CRON=1
```

Then copy the backups **off the VM**: a backup that dies with the VM is not one. GitLab can upload them itself to an
S3 bucket (`gitlab_rails['backup_upload_connection']` in `gitlab.rb`), for example a bucket of an S3-compatible
object storage; keep a week of them (`gitlab_rails['backup_keep_time'] = 604800`). Backups of whole VMs (Veeam, or
your provider's offer) are a good second layer, not a replacement for `gitlab-backup`.

**Test the restore** once, on a scratch VM, before you need it: install the **same** GitLab version, put back
`gitlab-secrets.json` and `gitlab.rb`, then `sudo gitlab-backup restore BACKUP=<timestamp>`.

**An upgrade** follows GitLab's **upgrade path**: from some versions you must stop at an intermediate one. The
[upgrade path tool](https://gitlab-com.gitlab.io/support/toolbox/upgrade-path/) lists the stops. For each one:

1. Take a **vSphere snapshot**: 📍 **right-click `gitlab` › Snapshots › Take Snapshot**.
2. `sudo gitlab-backup create`.
3. `sudo apt-mark unhold gitlab-ee && sudo apt install -y gitlab-ee=<version> && sudo apt-mark hold gitlab-ee`.
4. Check `sudo gitlab-ctl status`, a sign-in, a pipeline. Then **delete the snapshot**: a snapshot left behind grows
   and slows the VM, and it is not a backup.

Upgrade the runner after GitLab, the same way (`apt install gitlab-runner=<version>`).

![Backups: what to keep, and where](../diagrams/vs-05-backups.svg)

> **Cheatsheet — step 15**
> - 💾 **Nightly:** `gitlab-backup create CRON=1`, copied off the VM, a week kept
> - 🗝️ **Apart:** `gitlab-secrets.json` and `gitlab.rb`, never inside the backups
> - ⬆️ **Upgrade:** upgrade path, snapshot, backup, `apt install gitlab-ee=<version>`, delete the snapshot
> - ✅ **Remember:** a restore you never tested is a hope, not a backup

---

## Step 16 — Before you let the team in

| Check | How |
| --- | --- |
| Public sign-up is off | Admin › Settings › General › New user account restrictions: **Allow new user accounts** is not ticked |
| Two-factor login is enforced | Admin › Settings › General › Sign-in restrictions |
| Nobody uses `root` day to day | each person has an account; `root`'s password is in the password manager |
| Only the company reaches GitLab | `ufw` limited to the office's, the VPN's **and the runner's** addresses, with the company's certificate (Step 8), or no public address at all |
| SSH to the VMs takes keys only | the file `00-keys-only.conf`, on both VMs (below) |
| The OS updates itself | `unattended-upgrades` is on by default in Ubuntu; GitLab stays held (Step 9) |
| A backup ran last night, off the VM | the bucket has today's file |
| The restore was tested | Step 15, on a scratch VM |
| vSphere access is per person | one vSphere user each, only the office/VPN IP allowed to reach vCenter |

**SSH by key only, on both VMs.** Check first that your key opens the VM without a password. Then, on the VM:

```bash
echo 'PasswordAuthentication no' | sudo tee /etc/ssh/sshd_config.d/00-keys-only.conf
sudo systemctl restart ssh
sudo sshd -T | grep -i '^passwordauthentication'    # passwordauthentication no
```

Do not edit `/etc/ssh/sshd_config` for this: Ubuntu's installer may leave a file in `sshd_config.d/` that says `yes`.
Files there are read first, in the order of their names, and the first value wins: hence the `00`. Keep this window
open until a second `ssh` has worked.

> **Cheatsheet — step 16**
> - ✅ **Nine checks:** sign-up, 2FA, no root, who reaches it, SSH keys, OS updates, backup, restore, vSphere users
> - ✅ **Remember:** do them before the first colleague signs in, not after

---

## Step 17 — The whole build on one page

**The order**

1. Plan: sizes, two addresses from the block, DNS record asked for (Step 2).
2. vSphere: your IP authorised, Ubuntu ISO on a datastore (Steps 3, 4).
3. VM `gitlab`: VMNetwork, 50 + 200 GB, Ubuntu, manual IPv4, `arping` (Steps 5 to 7).
4. Data disk on `/var/opt/gitlab`, `ufw` (Step 8).
5. `EXTERNAL_URL="https://gitlab.example.com" apt install gitlab-ee`, `apt-mark hold` (Step 9).
6. HTTPS and the registry (Step 10).
7. Root password, sign-up off, 2FA, accounts, SMTP (Step 11).
8. VM `runner`: Docker, GitLab Runner, registered with `glrt-…` (Steps 12, 13).
9. A green pipeline, a clone, a registry login (Step 14).
10. Nightly backup off the VM, restore tested (Step 15), the checks of Step 16.

**Commands you will use again**

| I want to… | On | Command |
| --- | --- | --- |
| See GitLab's services | gitlab | `sudo gitlab-ctl status` |
| Apply a change of `gitlab.rb` | gitlab | `sudo gitlab-ctl reconfigure` |
| Read GitLab's logs | gitlab | `sudo gitlab-ctl tail` (one service: `sudo gitlab-ctl tail nginx`) |
| Check the whole installation | gitlab | `sudo gitlab-rake gitlab:check SANITIZE=true` |
| Back up now | gitlab | `sudo gitlab-backup create` |
| See the runner | runner | `sudo gitlab-runner status` · `sudo gitlab-runner list` |
| Read the runner's log | runner | `sudo journalctl -u gitlab-runner -f` |
| Clean old job images | runner | `sudo docker system prune -af --filter "until=168h"` |

> **Cheatsheet — the three rules of a company GitLab**
> - 🔒 **Private by default:** only the company reaches it, every person has an account, 2FA for all
> - 💾 **Recoverable:** a nightly backup off the VM, the two secret files apart, a restore tested
> - ✅ **Remember:** jobs run on the runner VM, never on GitLab's; upgrades follow the upgrade path

---

## Words

| Word | Meaning |
| --- | --- |
| Hosted vSphere | A vSphere of your own, on servers a provider runs for you |
| vSphere / vSphere Client | VMware's platform for VMs / its web page, where you create and manage them |
| Datastore | A storage space of vSphere where VM disks and ISO files live |
| VMNetwork | In this guide, the port group that carries your public IP block to the VMs |
| IP block | A range of public addresses (for example a /28, 16 addresses) rented from a provider or owned by your company; some are reserved |
| Thin provision | A virtual disk that takes only the space really written |
| Snapshot | A frozen state of a VM, to go back to after a failed change; not a backup |
| Linux package (Omnibus) | GitLab with all its parts (web server, database, Redis…) in one `apt` package |
| `gitlab.rb` / `reconfigure` | GitLab's settings file / the command that applies it |
| Runner, executor | The program that runs jobs / how it runs them (`docker`: a fresh container per job) |
| Upgrade path | The versions GitLab must go through, in order, to reach a newer one |

---

## Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| The vSphere page does not open | Your IP is not authorised | Have it added to vCenter's allowed addresses (provider's console, or the firewall in front) |
| The VM has no network | The adapter is not on VMNetwork, or not connected | VM › Edit Settings › Network adapter: VMNetwork, Connected |
| The VM's address answers nothing | A reserved address of the block, or a wrong gateway | Pick a free address and the gateway from the block's list; `arping` the gateway |
| The installer erased the data disk | Use an entire disk chose the 200 GB disk | Choose the 50 GB disk in the installer; prepare the other in Step 8 |
| `reconfigure` fails on Let's Encrypt | DNS not live yet, or port 80 closed | `getent hosts gitlab.example.com`, `ufw allow 80/tcp`, then `reconfigure` again |
| `initial_root_password` is missing | The 24 hours are over | `sudo gitlab-rake "gitlab:password:reset[root]"` |
| `git clone` refuses your password | Two-factor login is on | Use a personal access token as the password |
| The runner stays offline | Wrong URL or token, or the runner VM cannot reach GitLab on 443 | `sudo gitlab-runner verify`; `curl -I https://gitlab.example.com` from the runner |
| Jobs stay `pending` | No runner has the job's tags | Add the tag to the runner, or allow untagged jobs |
| GitLab is slow, the VM swaps | Not enough memory | vSphere: shut down, Edit Settings › Memory: 16 GB, power on |
| An upgrade fails with a migration error | A stop of the upgrade path was skipped | Revert the snapshot, follow the upgrade path tool |
| A restore says secrets are missing | `gitlab-secrets.json` was not kept | Keep it apart from the backups, from day one |

---

## In a real project

This guide puts both VMs on public addresses because it is the shortest way to a working GitLab. A company usually
goes one step further: the VMs sit on a **private network** (a VLAN of the vSphere, joined to the
office by a private link or a VPN), and only a firewall or reverse proxy faces the internet, if anything does. More
runners are added as the team grows, often one per kind of job (builds, deployments to production on a protected
runner), exactly the four tags the lab spreads over one machine. Large teams split GitLab itself into several VMs
(database, Gitaly for the repos, the web part) following GitLab's reference architectures. The steps of this guide
stay the base: a pinned version, data on its own disk, HTTPS, accounts with two-factor login, nightly backups kept
away, and upgrades along the upgrade path.
