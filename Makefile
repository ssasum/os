# Run `make` for the list of commands. Needs Linux with podman.
SHELL := /bin/bash
include os.env

LOCAL     := localhost/$(OS_ID):dev
IMAGE_REF := ghcr.io/$(IMAGE_OWNER)/$(OS_ID)
# What `make disk` and `make iso` are built from. CI sets this to the published image.
SOURCE    ?= $(LOCAL)
# The disk builder only sees root's images, so everything runs through sudo.
PODMAN    := sudo podman
REGISTRY  := localhost:5000

.DEFAULT_GOAL := help
.PHONY: help lint image test-image disk iso run test-vm test-update clean

help: ## Show this list
	@grep -hE '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'

lint: ## Fast checks on the source files (seconds)
	shellcheck $$(git ls-files -co --exclude-standard '*.sh') system/usr/libexec/hearth-install-apps
	python3 -m pytest -q tests/static

image: ## Build the OS image
	$(PODMAN) build --pull=newer -t $(LOCAL) \
	  --build-arg BASE_IMAGE=$(BASE_IMAGE) --build-arg FEDORA_VERSION=$(FEDORA_VERSION) \
	  --build-arg OS_NAME="$(OS_NAME)" --build-arg OS_ID=$(OS_ID) \
	  --build-arg OS_VERSION=$(OS_VERSION) --build-arg IMAGE_REF=$(IMAGE_REF) .

test-image: ## Check the contents of the built image, without booting it
	$(PODMAN) run --rm -i --network=none -e OS_NAME="$(OS_NAME)" -e OS_ID=$(OS_ID) $(LOCAL) bash -s < tests/image/check.sh

disk: ## Turn the image into a virtual machine disk
	mkdir -p output .work
	printf '[[customizations.filesystem]]\nmountpoint = "/"\nminsize = "30 GiB"\n' > .work/disk.toml
	$(call builder,qcow2,.work/disk.toml)

iso: ## Make an installer (use in a VM first: installing can erase a disk)
	mkdir -p output .work
	sed 's|@IMAGE@|$(IMAGE_REF):stable|' disk/iso.toml > .work/iso.toml
	$(call builder,anaconda-iso,.work/iso.toml)

define builder
	$(PODMAN) run --rm --privileged --pull=newer --security-opt label=type:unconfined_t \
	  -v ./$(2):/config.toml:ro -v ./output:/output \
	  -v /var/lib/containers/storage:/var/lib/containers/storage \
	  $(BUILDER_IMAGE) --type $(1) --rootfs btrfs --use-librepo=True \
	  --chown $$(id -u):$$(id -g) $(SOURCE)
endef

run: ## Open the VM in a window and try the desktop
	python3 tests/vm/vm.py output/qcow2/disk.qcow2

test-vm: ## Boot the VM and check security, desktop and services
	python3 -m pytest -v tests/vm/test_boot.py

test-update: ## Update the VM to a new version, then roll it back
	$(PODMAN) run -d --replace --name hearth-registry -p 127.0.0.1:5000:5000 docker.io/library/registry:2
	printf 'FROM $(SOURCE)\nRUN touch /usr/share/hearth/next-version\n' | $(PODMAN) build -t $(REGISTRY)/$(OS_ID):next -
	$(PODMAN) push --tls-verify=false $(REGISTRY)/$(OS_ID):next
	UPDATE_IMAGE=10.0.2.2:5000/$(OS_ID):next python3 -m pytest -v tests/vm/test_update.py; \
	  status=$$?; $(PODMAN) rm -f hearth-registry; exit $$status

clean: ## Delete built disks and temporary files
	rm -rf output .work
