$(document).ready(function () {

    eel.init()()

    $('.text').textillate({
        loop: true,
        sync: true,
        in: {
            effect: "bounceIn",
        },
        out: {
            effect: "bounceOut",
        },

    });

    // Siri configuration
    var siriWave = new SiriWave({
        container: document.getElementById("siri-container"),
        width: 800,
        height: 200,
        style: "ios9",
        amplitude: "1",
        speed: "0.30",
        autostart: true
    });

    // Siri message animation
    $('.siri-message').textillate({
        loop: true,
        sync: true,
        in: {
            effect: "fadeInUp",
            sync: true,
        },
        out: {
            effect: "fadeOutUp",
            sync: true,
        },

    });

    // mic button click event

    $("#MicBtn").click(function () {
        eel.playAssistantSound()
        $("#Oval").attr("hidden", true);
        $("#SiriWave").attr("hidden", false);
        eel.allCommands()()
    });


    function doc_keyUp(e) {
        // this would test for whichever key is 40 (down arrow) and the ctrl key at the same time

        if (e.key === 'j' && e.metaKey) {
            eel.playAssistantSound()
            $("#Oval").attr("hidden", true);
            $("#SiriWave").attr("hidden", false);
            eel.allCommands()()
        }
    }
    document.addEventListener('keyup', doc_keyUp, false);

    // to play assisatnt 
    function PlayAssistant(message) {

        if (message != "") {

            $("#Oval").attr("hidden", true);
            $("#SiriWave").attr("hidden", false);
            eel.allCommands(message);
            $("#chatbox").val("")
            $("#MicBtn").attr('hidden', false);
            $("#SendBtn").attr('hidden', true);

        }

    }

    // toogle fucntion to hide and display mic and send button 
    function ShowHideButton(message) {
        if (message.length == 0) {
            $("#MicBtn").attr('hidden', false);
            $("#SendBtn").attr('hidden', true);
        }
        else {
            $("#MicBtn").attr('hidden', true);
            $("#SendBtn").attr('hidden', false);
        }
    }

    // key up event handler on text box
    $("#chatbox").keyup(function () {

        let message = $("#chatbox").val();
        ShowHideButton(message)

    });

    // send button event handler
    $("#SendBtn").click(function () {

        let message = $("#chatbox").val()
        PlayAssistant(message)

    });


    // enter press event handler on chat box
    $("#chatbox").keypress(function (e) {
        key = e.which;
        if (key == 13) {
            let message = $("#chatbox").val()
            PlayAssistant(message)
        }
    });


    // Settings Code

    eel.personalInfo()();
    eel.displaySysCommand()();
    eel.displayWebCommand()();
    eel.displayPhoneBookCommand()();



    // Execute: python side :
    eel.expose(getData)
    function getData(user_info) {
        let data = JSON.parse(user_info);
        let idsPersonalInfo = ['OwnerName', 'Designation', 'MobileNo', 'Email', 'City']
        let idsInputInfo = ['InputOwnerName', 'InputDesignation', 'InputMobileNo', 'InputEmail', 'InputCity']

        for (let i = 0; i < data.length; i++) {
            hashid = "#" + idsPersonalInfo[i]
            $(hashid).text(data[i]);
            $("#" + idsInputInfo[i]).val(data[i]);
        }

    }

    // Personal Data Update Button:

    $("#UpdateBtn").click(function () {

        let OwnerName = $("#InputOwnerName").val();
        let Designation = $("#InputDesignation").val();
        let MobileNo = $("#InputMobileNo").val();
        let Email = $("#InputEmail").val();
        let City = $("#InputCity").val();

        if (OwnerName.length > 0 && Designation.length > 0 && MobileNo.length > 0 && Email.length > 0 && City.length > 0) {
            eel.updatePersonalInfo(OwnerName, Designation, MobileNo, Email, City)

            swal({
                title: "Updated Successfully",
                icon: "success",
            });


        }
        else {
            const toastLiveExample = document.getElementById('liveToast')
            const toast = new bootstrap.Toast(toastLiveExample)

            $("#ToastMessage").text("All Fields Medatory");

            toast.show()
        }

    });


    // Display System Command Method
    eel.expose(displaySysCommand)
    function displaySysCommand(array) {

        let data = JSON.parse(array);
        console.log(data)

        let placeholder = document.querySelector("#TableData");
        placeholder.innerHTML = "";
        let index = 0
        for (let i = 0; i < data.length; i++) {
            index++
            let tr = document.createElement("tr");

            let td1 = document.createElement("td");
            td1.className = "text-light";
            td1.textContent = index;
            tr.appendChild(td1);

            let td2 = document.createElement("td");
            td2.className = "text-light";
            td2.textContent = data[i][1];
            tr.appendChild(td2);

            let td3 = document.createElement("td");
            td3.className = "text-light";
            td3.textContent = data[i][2];
            tr.appendChild(td3);

            let td4 = document.createElement("td");
            td4.className = "text-light";
            let btn = document.createElement("button");
            btn.id = data[i][0];
            btn.onclick = function() { SysDeleteID(this.id) };
            btn.className = "btn btn-sm btn-glow-red";
            btn.textContent = "Delete";
            td4.appendChild(btn);
            tr.appendChild(td4);

            placeholder.appendChild(tr);

            // console.log(data[i][0])
            // console.log(data[i][1])


        }

    }

    // Add System Command Button
    $("#SysCommandAddBtn").click(function () {

        let key = $("#SysCommandKey").val();
        let value = $("#SysCommandValue").val();

        if (key.length > 0 && value.length) {
            eel.addSysCommand(key, value)

            swal({
                title: "Updated Successfully",
                icon: "success",
            });
            eel.displaySysCommand()();
            $("#SysCommandKey").val("");
            $("#SysCommandValue").val("");


        }
        else {
            const toastLiveExample = document.getElementById('liveToast')
            const toast = new bootstrap.Toast(toastLiveExample)

            $("#ToastMessage").text("All Fields Medatory");

            toast.show()
        }

    });


    // Display Web Commands Table
    eel.expose(displayWebCommand)
    function displayWebCommand(array) {

        let data = JSON.parse(array);
        console.log(data)

        let placeholder = document.querySelector("#WebTableData");
        placeholder.innerHTML = "";
        let index = 0
        for (let i = 0; i < data.length; i++) {
            index++
            let tr = document.createElement("tr");

            let td1 = document.createElement("td");
            td1.className = "text-light";
            td1.textContent = index;
            tr.appendChild(td1);

            let td2 = document.createElement("td");
            td2.className = "text-light";
            td2.textContent = data[i][1];
            tr.appendChild(td2);

            let td3 = document.createElement("td");
            td3.className = "text-light";
            td3.textContent = data[i][2];
            tr.appendChild(td3);

            let td4 = document.createElement("td");
            td4.className = "text-light";
            let btn = document.createElement("button");
            btn.id = data[i][0];
            btn.onclick = function() { WebDeleteID(this.id) };
            btn.className = "btn btn-sm btn-glow-red";
            btn.textContent = "Delete";
            td4.appendChild(btn);
            tr.appendChild(td4);

            placeholder.appendChild(tr);

            // console.log(data[i][0])
            // console.log(data[i][1])


        }

    }


    // Add Web Commands

    $("#WebCommandAddBtn").click(function () {

        let key = $("#WebCommandKey").val();
        let value = $("#WebCommandValue").val();

        if (key.length > 0 && value.length) {
            eel.addWebCommand(key, value)

            swal({
                title: "Updated Successfully",
                icon: "success",
            });
            eel.displayWebCommand()();
            $("#WebCommandKey").val("");
            $("#WebCommandValue").val("");


        }
        else {
            const toastLiveExample = document.getElementById('liveToast')
            const toast = new bootstrap.Toast(toastLiveExample)

            $("#ToastMessage").text("All Fields Medatory");

            toast.show()
        }

    });


    // Display Phone Book

    eel.expose(displayPhoneBookCommand)
    function displayPhoneBookCommand(array) {

        let data = JSON.parse(array);
        console.log(data)

        let placeholder = document.querySelector("#ContactTableData");
        placeholder.innerHTML = "";
        let index = 0
        for (let i = 0; i < data.length; i++) {
            index++
            let tr = document.createElement("tr");

            let td1 = document.createElement("td");
            td1.className = "text-light";
            td1.textContent = index;
            tr.appendChild(td1);

            let td2 = document.createElement("td");
            td2.className = "text-light";
            td2.textContent = data[i][1];
            tr.appendChild(td2);

            let td3 = document.createElement("td");
            td3.className = "text-light";
            td3.textContent = data[i][2];
            tr.appendChild(td3);

            let td4 = document.createElement("td");
            td4.className = "text-light";
            td4.textContent = data[i][3];
            tr.appendChild(td4);

            let td5 = document.createElement("td");
            td5.className = "text-light";
            td5.textContent = data[i][4];
            tr.appendChild(td5);

            let td6 = document.createElement("td");
            td6.className = "text-light";
            let btn = document.createElement("button");
            btn.id = data[i][0];
            btn.onclick = function() { ContactDeleteID(this.id) };
            btn.className = "btn btn-sm btn-glow-red";
            btn.textContent = "Delete";
            td6.appendChild(btn);
            tr.appendChild(td6);

            placeholder.appendChild(tr);

        }

    }

    // Add Contacts to database

    $("#AddContactBtn").click(function () {

        let Name = $("#InputContactName").val();
        let MobileNo = $("#InputContactMobileNo").val();
        let Email = $("#InputContactEmail").val();
        let City = $("#InputContactCity").val();

        if (Name.length > 0 && MobileNo.length > 0) {

            if (Email.length < 0) {
                Email = "";
            }
            else if (City < 0) {
                City = "";
            }

            eel.InsertContacts(Name, MobileNo, Email, City)

            swal({
                title: "Updated Successfully",
                icon: "success",
            });

            $("#InputContactName").val("");
            $("#InputContactMobileNo").val("");
            $("#InputContactEmail").val("");
            $("#InputContactCity").val("");
            eel.displayPhoneBookCommand()()

        }
        else {
            const toastLiveExample = document.getElementById('liveToast')
            const toast = new bootstrap.Toast(toastLiveExample)

            $("#ToastMessage").text("Name and Mobile number Madatory");

            toast.show()
        }

    });




});

function SysDeleteID(clicked_id) {


    // console.log(clicked_id);
    eel.deleteSysCommand(clicked_id)
    eel.displaySysCommand()();

}

function WebDeleteID(clicked_id) {


    // console.log(clicked_id);
    eel.deleteWebCommand(clicked_id)
    eel.displayWebCommand()();


}
function ContactDeleteID(clicked_id) {

    // console.log(clicked_id);
    eel.deletePhoneBookCommand(clicked_id)
    eel.displayPhoneBookCommand()();

}