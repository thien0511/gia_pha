(function () {
  "use strict";

  const root = document.getElementById("giaPhaPrototype");
  const screens = Array.from(root.querySelectorAll(".screen"));
  const appBar = document.getElementById("appBar");
  const appBarTitle = document.getElementById("appBarTitle");
  const backButton = document.getElementById("backButton");
  const homeButton = document.getElementById("homeButton");
  const toast = document.getElementById("toast");
  const modalBackdrop = document.getElementById("modalBackdrop");
  const dialogTitle = document.getElementById("dialogTitle");
  const dialogBody = document.getElementById("dialogBody");
  const dialogActions = document.getElementById("dialogActions");

  const people = [
    { id: "ong-to", name: "Nguyễn Văn Tổ", initials: "VT", years: "1920–1998", hometown: "Nam Định", residence: "Nam Định", anniversary: "4/3 âm lịch · 20/4/2026 dương lịch", parents: "Chưa có dữ liệu", spouse: "Trần Thị Lan", children: "Nguyễn Văn Minh", aliases: "cu to" },
    { id: "ba-lan", name: "Nguyễn Thị Lan", initials: "LT", years: "1924–2005", hometown: "Nam Định", residence: "Nam Định", anniversary: "12/7 âm lịch · 25/8/2026 dương lịch", parents: "Nguyễn Văn Bình · Phạm Thị Liên", spouse: "Nguyễn Văn Tổ", children: "Nguyễn Văn Minh", aliases: "ba lan" },
    { id: "ong-minh", name: "Nguyễn Văn Minh", initials: "VM", years: "Sinh năm 1950", hometown: "Nam Định", residence: "Hà Nội", anniversary: "Không có", parents: "Nguyễn Văn Tổ · Trần Thị Lan", spouse: "Trần Thị Hoa", children: "Nguyễn Văn Hùng · Nguyễn Thị Mai", aliases: "bac minh" },
    { id: "ba-hoa", name: "Trần Thị Hoa", initials: "TH", years: "Sinh năm 1954", hometown: "Hà Nam", residence: "Hà Nội", anniversary: "Không có", parents: "Chưa mở rộng trong dòng họ", spouse: "Nguyễn Văn Minh", children: "Nguyễn Văn Hùng · Nguyễn Thị Mai", aliases: "ba hoa" },
    { id: "anh-hung", name: "Nguyễn Văn Hùng", initials: "VH", years: "Sinh năm 1978", hometown: "Nam Định", residence: "Hà Nội", anniversary: "Không có", parents: "Nguyễn Văn Minh · Trần Thị Hoa", spouse: "Lê Thị Hạnh", children: "Nguyễn Minh Anh", aliases: "anh hung" },
    { id: "chi-mai", name: "Nguyễn Thị Mai", initials: "TM", years: "Sinh năm 1982", hometown: "Nam Định", residence: "Đà Nẵng", anniversary: "Không có", parents: "Nguyễn Văn Minh · Trần Thị Hoa", spouse: "Phạm Quốc Tuấn", children: "Phạm Minh Khang", aliases: "chi mai" },
    { id: "ong-an", name: "Nguyễn Văn An", initials: "VA", years: "1936–2010", hometown: "Nam Định", residence: "Nam Định", anniversary: "17/7 âm lịch · 30/8/2026 dương lịch", parents: "Nguyễn Văn Định · Vũ Thị Tâm", spouse: "Phạm Thị Hồng", children: "Nguyễn Văn Bình", aliases: "ong an" },
    { id: "ong-phuc", name: "Nguyễn Văn Phúc", initials: "VP", years: "1942–2018", hometown: "Nam Định", residence: "Hải Phòng", anniversary: "30/7 âm lịch · 12/9/2026 dương lịch", parents: "Nguyễn Văn Tổ · Trần Thị Lan", spouse: "Đỗ Thị Vân", children: "Nguyễn Văn Thành", aliases: "ong phuc" },
    { id: "ba-thu", name: "Trần Thị Thu", initials: "TT", years: "1948–2020", hometown: "Thái Bình", residence: "Hà Nội", anniversary: "8/8 âm lịch · 18/9/2026 dương lịch", parents: "Trần Văn Mạnh · Lê Thị Nga", spouse: "Nguyễn Văn Quý", children: "Nguyễn Thị Dung", aliases: "ba thu" }
  ];

  const accounts = {
    "0912345678": { pin: "123456", role: "viewer", name: "bác Minh" },
    "0987000000": { pin: "654321", role: "admin", name: "quản trị viên" }
  };

  const state = {
    screen: "login",
    history: [],
    role: "viewer",
    userName: "bác Minh",
    selectedPersonId: "ong-minh",
    loginAttempts: 0,
    loginLocked: false,
    treeScale: 1,
    wizardStep: 1,
    toastTimer: null
  };

  function normalizeText(value) {
    return String(value || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/đ/g, "d")
      .replace(/Đ/g, "D")
      .toLowerCase()
      .trim();
  }

  function normalizePhone(value) {
    return String(value || "").replace(/\D/g, "");
  }

  function iconUse(id) {
    return `<svg aria-hidden="true"><use href="#${id}"></use></svg>`;
  }

  function getPerson(id) {
    return people.find((person) => person.id === id) || people[2];
  }

  function showToast(message) {
    window.clearTimeout(state.toastTimer);
    toast.textContent = message;
    toast.hidden = false;
    state.toastTimer = window.setTimeout(() => {
      toast.hidden = true;
    }, 3200);
  }

  function closeDialog() {
    modalBackdrop.hidden = true;
    dialogActions.innerHTML = "";
  }

  function openDialog(title, body, actions) {
    dialogTitle.textContent = title;
    dialogBody.textContent = body;
    dialogActions.innerHTML = "";
    actions.forEach((action) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = action.primary ? "primary-button" : "secondary-button";
      button.textContent = action.label;
      button.addEventListener("click", action.onClick);
      dialogActions.appendChild(button);
    });
    modalBackdrop.hidden = false;
    dialogActions.querySelector("button:last-child").focus();
  }

  function canOpenScreen(name) {
    const adminScreens = new Set(["admin", "add-child", "backup"]);
    if (adminScreens.has(name) && state.role !== "admin") {
      showToast("Chức năng này chỉ dành cho quản trị viên.");
      return false;
    }
    return true;
  }

  function updateRoleVisibility() {
    root.querySelectorAll(".admin-only").forEach((element) => {
      element.hidden = state.role !== "admin";
    });
    document.getElementById("welcomeName").textContent = state.userName;
    document.getElementById("roleLabel").textContent = state.role === "admin"
      ? "Tài khoản quản trị viên · Có quyền chỉnh sửa"
      : "Tài khoản thành viên · Chỉ xem";
  }

  function goTo(name, options) {
    const settings = Object.assign({ push: true }, options);
    if (!canOpenScreen(name)) return;
    if (settings.push && state.screen !== name) state.history.push(state.screen);
    state.screen = name;
    screens.forEach((screen) => {
      screen.classList.toggle("is-active", screen.id === `screen-${name}`);
    });
    const activeScreen = document.getElementById(`screen-${name}`);
    appBar.hidden = name === "login";
    if (name !== "login") {
      appBarTitle.textContent = activeScreen.dataset.title;
      backButton.hidden = name === "home";
      homeButton.hidden = name === "home";
    }
    if (name === "search") renderSearchResults(document.getElementById("searchInput").value);
    if (name === "profile") renderProfile(state.selectedPersonId);
    if (name === "add-child") resetWizard();
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  function goBack() {
    const previous = state.history.pop() || "home";
    goTo(previous, { push: false });
  }

  function goHome() {
    state.history = [];
    goTo("home", { push: false });
  }

  function personRowMarkup(person) {
    return `
      <button class="person-row" type="button" data-person="${person.id}">
        <span class="avatar" aria-hidden="true">${person.initials}</span>
        <span class="row-copy"><strong>${person.name}</strong><small>${person.years} · Cha mẹ: ${person.parents}</small></span>
        ${iconUse("icon-chevron-right")}
      </button>`;
  }

  function renderSearchResults(query) {
    const normalizedQuery = normalizeText(query);
    const matches = people.filter((person) => {
      const haystack = normalizeText(`${person.name} ${person.aliases}`);
      return !normalizedQuery || haystack.includes(normalizedQuery);
    }).slice(0, 6);
    const results = document.getElementById("searchResults");
    const empty = document.getElementById("searchEmpty");
    const count = document.getElementById("searchCount");
    results.innerHTML = matches.map(personRowMarkup).join("");
    results.hidden = matches.length === 0;
    empty.hidden = matches.length !== 0;
    count.textContent = `${matches.length} kết quả`;
  }

  function renderProfile(personId) {
    const person = getPerson(personId);
    document.getElementById("profileAvatar").textContent = person.initials;
    document.getElementById("profileName").textContent = person.name;
    document.getElementById("profileYears").textContent = person.years;
    document.getElementById("profileHometown").textContent = person.hometown;
    document.getElementById("profileResidence").textContent = person.residence;
    document.getElementById("profileAnniversary").textContent = person.anniversary;
    document.getElementById("profileParents").textContent = person.parents;
    document.getElementById("profileSpouse").textContent = person.spouse;
    document.getElementById("profileChildren").textContent = person.children;
    document.getElementById("profileAddChild").hidden = state.role !== "admin";
  }

  function selectPerson(personId, destination) {
    state.selectedPersonId = personId;
    if (destination) goTo(destination);
  }

  function updateTreeSelection(personId) {
    const person = getPerson(personId);
    state.selectedPersonId = person.id;
    root.querySelectorAll("[data-tree-person]").forEach((button) => {
      button.classList.toggle("is-selected", button.dataset.treePerson === person.id);
    });
    document.getElementById("treeFocusText").textContent = `Đang xem quanh ${person.name}`;
    const panel = document.getElementById("treeSelection");
    panel.querySelector("strong").textContent = person.name;
    panel.querySelector("small").textContent = "Đã đặt làm trung tâm cây";
  }

  function setTreeScale(value) {
    state.treeScale = Math.min(1.2, Math.max(0.8, value));
    document.getElementById("familyTree").style.transform = `scale(${state.treeScale})`;
  }

  function updateWizard() {
    root.querySelectorAll(".wizard-step").forEach((step) => {
      step.classList.toggle("is-active", Number(step.dataset.step) === state.wizardStep);
    });
    root.querySelectorAll("[data-step-marker]").forEach((marker) => {
      const step = Number(marker.dataset.stepMarker);
      marker.classList.toggle("is-current", step === state.wizardStep);
      marker.classList.toggle("is-complete", step < state.wizardStep);
    });
    document.getElementById("wizardBack").hidden = state.wizardStep === 1;
    document.getElementById("wizardNext").hidden = state.wizardStep === 3;
    document.getElementById("wizardSave").hidden = state.wizardStep !== 3;
    if (state.wizardStep === 3) {
      document.getElementById("confirmChildName").textContent = document.getElementById("childName").value.trim();
      document.getElementById("confirmChildYear").textContent = `Sinh năm ${document.getElementById("childYear").value || "chưa rõ"} · ${document.getElementById("childGender").value}`;
    }
  }

  function resetWizard() {
    state.wizardStep = 1;
    document.getElementById("childFormError").hidden = true;
    updateWizard();
  }

  root.addEventListener("click", (event) => {
    const navButton = event.target.closest("[data-nav]");
    if (navButton) {
      goTo(navButton.dataset.nav);
      return;
    }
    const personButton = event.target.closest("[data-person]");
    if (personButton) {
      selectPerson(personButton.dataset.person, "profile");
      return;
    }
    const treeButton = event.target.closest("[data-tree-person]");
    if (treeButton) updateTreeSelection(treeButton.dataset.treePerson);
  });

  document.getElementById("loginForm").addEventListener("submit", (event) => {
    event.preventDefault();
    const error = document.getElementById("loginError");
    if (state.loginLocked) {
      error.textContent = "Tài khoản tạm khóa do nhập sai nhiều lần. Hãy nhờ quản trị viên mở khóa.";
      error.hidden = false;
      return;
    }
    const phone = normalizePhone(document.getElementById("phoneInput").value);
    const pin = document.getElementById("pinInput").value;
    const account = accounts[phone];
    if (!account || account.pin !== pin) {
      state.loginAttempts += 1;
      if (state.loginAttempts >= 3) {
        state.loginLocked = true;
        error.textContent = "Tài khoản đã tạm khóa sau ba lần nhập sai. Hãy nhờ quản trị viên mở khóa.";
      } else {
        error.textContent = `Số điện thoại hoặc PIN chưa đúng. Còn ${3 - state.loginAttempts} lần thử.`;
      }
      error.hidden = false;
      return;
    }
    state.role = account.role;
    state.userName = account.name;
    state.loginAttempts = 0;
    error.hidden = true;
    updateRoleVisibility();
    state.history = [];
    goTo("home", { push: false });
  });

  backButton.addEventListener("click", goBack);
  homeButton.addEventListener("click", goHome);
  document.getElementById("searchInput").addEventListener("input", (event) => renderSearchResults(event.target.value));
  document.getElementById("profileTreeButton").addEventListener("click", () => {
    updateTreeSelection(state.selectedPersonId);
    goTo("tree");
  });
  document.getElementById("viewSelectedProfile").addEventListener("click", () => goTo("profile"));
  document.getElementById("zoomInButton").addEventListener("click", () => setTreeScale(state.treeScale + 0.1));
  document.getElementById("zoomOutButton").addEventListener("click", () => setTreeScale(state.treeScale - 0.1));
  document.getElementById("resetTreeButton").addEventListener("click", () => {
    setTreeScale(1);
    updateTreeSelection("ong-minh");
  });

  document.getElementById("trashButton").addEventListener("click", () => {
    openDialog("Thùng rác", "Có 1 hồ sơ đã xoá: Nguyễn Văn Bình. Hồ sơ có thể được khôi phục.", [
      { label: "Đóng", onClick: closeDialog },
      { label: "Khôi phục hồ sơ", primary: true, onClick: () => { closeDialog(); showToast("Đã khôi phục hồ sơ Nguyễn Văn Bình."); } }
    ]);
  });

  document.getElementById("wizardNext").addEventListener("click", () => {
    const error = document.getElementById("childFormError");
    if (state.wizardStep === 1 && !document.getElementById("childName").value.trim()) {
      error.hidden = false;
      return;
    }
    error.hidden = true;
    state.wizardStep = Math.min(3, state.wizardStep + 1);
    updateWizard();
  });

  document.getElementById("wizardBack").addEventListener("click", () => {
    state.wizardStep = Math.max(1, state.wizardStep - 1);
    updateWizard();
  });

  document.getElementById("addChildForm").addEventListener("submit", (event) => {
    event.preventDefault();
    const name = document.getElementById("childName").value.trim();
    showToast(`Đã thêm ${name} là con của Nguyễn Văn Minh.`);
    state.selectedPersonId = "ong-minh";
    goTo("profile");
  });

  document.getElementById("exportBackupButton").addEventListener("click", () => {
    showToast("Đã mô phỏng xuất gia-pha-20260825-1200.zip.");
  });

  document.getElementById("backupFile").addEventListener("change", (event) => {
    const file = event.target.files[0];
    document.getElementById("selectedFileName").textContent = file ? file.name : "Chưa chọn tệp";
    document.getElementById("backupPreview").hidden = true;
  });

  document.getElementById("inspectBackupButton").addEventListener("click", () => {
    const file = document.getElementById("backupFile").files[0];
    if (!file) {
      showToast("Hãy chọn một gói ZIP trước khi kiểm tra.");
      return;
    }
    document.getElementById("backupPreview").hidden = false;
    showToast("Gói sao lưu hợp lệ. Hãy kiểm tra số lượng trước khi khôi phục.");
  });

  document.getElementById("cancelRestoreButton").addEventListener("click", () => {
    document.getElementById("backupPreview").hidden = true;
    showToast("Đã hủy khôi phục. Dữ liệu hiện tại không thay đổi.");
  });

  document.getElementById("restoreButton").addEventListener("click", () => {
    openDialog("Xác nhận khôi phục", "Ứng dụng sẽ tạo một bản sao lưu hiện tại rồi thay toàn bộ dữ liệu gia phả. Bạn có muốn tiếp tục?", [
      { label: "Không, quay lại", onClick: closeDialog },
      { label: "Có, khôi phục", primary: true, onClick: () => { closeDialog(); document.getElementById("backupPreview").hidden = true; showToast("Đã mô phỏng khôi phục thành công 200 thành viên và 200 ảnh."); } }
    ]);
  });

  modalBackdrop.addEventListener("click", (event) => {
    if (event.target === modalBackdrop) closeDialog();
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !modalBackdrop.hidden) closeDialog();
  });

  renderSearchResults("");
  updateRoleVisibility();
  updateTreeSelection("ong-minh");

  window.giaPhaPrototype = {
    goTo,
    getState: () => Object.assign({}, state),
    loginAsViewer: () => { state.role = "viewer"; state.userName = "bác Minh"; updateRoleVisibility(); goHome(); },
    loginAsAdmin: () => { state.role = "admin"; state.userName = "quản trị viên"; updateRoleVisibility(); goHome(); }
  };
}());
