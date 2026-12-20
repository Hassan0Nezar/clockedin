// open or close the dropdown menu
const menuBtn = document.getElementById("menuBtn");
const menu = document.getElementById("dropdownMenu");

menuBtn.addEventListener("click", function (e) {
    e.stopPropagation(); // so the click below doesn't close it straight away
    menu.classList.toggle("show");
});

// clicking anywhere else closes it
document.addEventListener("click", function () {
    menu.classList.remove("show");
});

// dark mode button: flip the theme and remember it
const themeBtn = document.getElementById("themeBtn");

themeBtn.addEventListener("click", function () {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("theme", next);
});

// text of a row, using the selected value for dropdowns
function rowText(row) {
    let text = "";
    row.querySelectorAll("td").forEach(function (cell) {
        const select = cell.querySelector("select");
        text += " " + (select ? select.value : cell.textContent);
    });
    return text.toLowerCase();
}

// search box above every table (skip tables marked data-nosearch)
document.querySelectorAll(".table-scroll").forEach(function (box) {
    if (box.hasAttribute("data-nosearch")) return;

    const input = document.createElement("input");
    input.type = "search";
    input.className = "table-search";
    input.placeholder = "Search this table...";
    box.before(input);

    // hide rows that don't contain the text
    input.addEventListener("input", function () {
        const query = input.value.toLowerCase();
        box.querySelectorAll("tbody tr").forEach(function (row) {
            if (row.querySelector(".empty-row")) return; // leave the "nothing here" row alone
            row.style.display = rowText(row).includes(query) ? "" : "none";
        });
    });
});
