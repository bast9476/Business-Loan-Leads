if (typeof (gcr.acc.bsd.uccsearch) == 'undefined') gcr.acc.bsd.uccsearch = $({})
gcr.acc.bsd.uccsearch.loadViewModel = function (urls, elements, enableRequiredFields, showLienNumberRadioButton) {
	var self = this;

	// Set a default value for enableRequiredFields if it is not provided
	enableRequiredFields = (typeof enableRequiredFields !== 'undefined') ? enableRequiredFields : false;
	showLienNumberRadioButton = (typeof showLienNumberRadioButton !== 'undefined') ? showLienNumberRadioButton : false;

	var settings = {
		Constants:
		{
			SearchType: {
				Name: "Name",
				Id: "Id"
			}
		},
		UI:
		{
			$FormID: $('#frm_UCCSearch'),
			$LienType: $('#ddlLienType'),
			$FilingNoRadio: $('#rdbFilingNo'),
			$LienNoRadio: $('#rdbLienNo'),
			$DebtorNameRadio: $('#rdbDebtor'),
			$SecuredPartyNameRadio: $('#rdbSecuredParty'),
			$FilingNo: $('#UCCSearch_UCCSearch_txtFilingNo'),
			$LienNo: $('#UCCSearch_UCCSearch_txtLienNo'),
			$SelectedSearchLogic: $('#ddlSearchLogic'),

			$OrganizationRadio: $('#rdbOrg'),
			$OrgName: $('#UCCSearch_UCCSerach_txtOrgName'),

			$IndividualRadio: $('#rdbIndividual'),
			$FirstName: $('#UCCSearch_UCCSerach_txtFirstName'),
			$MiddleName: $('#UCCSearch_UCCSerach_txtMiddleName'),
			$LastName: $('#UCCSearch_UCCSerach_txtLastName'),
			$Suffix: $('#ddlSuffix'),
			$Address1: $('#UCCSearch_UCCSerach_txtAddr1'),
			$Address2: $('#UCCSearch_UCCSerach_txtAddr2'),
			$Country: $('#UCCSearch_UCCSerach_txtCountry'),
			$State: $('#UCCSearch_UCCSerach_txtState'),
			$City: $('#UCCSearch_UCCSerach_txtCity'),
			$zip5: $('#UCCSearch_UCCSerach_txtZip'),

			$FilingType: $('#ddlFilingType'),
			$LienStatus: $('#ddlLienStatus'),
			$LienAction: $('#divLienAction'),
			$LienActionType: $('#divLienActionType'),
			$FilingDateFrom: $('#UCCSearch_UCCSerach_txtFilingDateFrom'),
			$FilingDateTo: $('#UCCSearch_UCCSerach_txtFilingDateTo'),
			$LapseDateFrom: $('#UCCSearch_UCCSerach_txtLapseDateFrom'),
			$LapseDateTo: $('#UCCSearch_UCCSerach_txtLapseDateTo'),
			$UCCSearchTable: $('#tblSearch'),
			$FilingNoRow: $('#trFilingNo'),
			$LienNoRow: $('#trLienNo'),
			$DebtorSecuredpartyRow: $('#trDebtor'),
			$MainTable: $('#tblMain'),
			$SelectedRadio: $("#rdbType")
		},
		URLs:
		{
			GetUCCSearchResults: urls.GetSearchData,
			GetLienInfo: urls.GetLienInfo
		},
		ElementIds:
		{
			SearchResultsDiv: elements.SearchResults
		}
	};
	self.Settings = settings;
	//// This function is called for type of search in LIEN
	self.RadioButtonClick = function (selectedRadio) {
        settings.UI.$DebtorSecuredpartyRow.hide();
		settings.UI.$FilingNoRow.hide();
		settings.UI.$LienNoRow.hide();

		// Always show Organization Name fields
		$("#UCCSearch_UCCSearch_lblOrg").closest('.col-sm-2, .col-lg-2, .col-md-2').show();
		$("#UCCSearch_UCCSerach_txtOrgName").closest('.col-sm-3, .col-md-3, .col-lg-3').show();

        if (selectedRadio == 'FilingNo') {
            settings.UI.$FilingNoRow.show();
			settings.UI.$FilingNo.focus();
			$('#divLienActionType').hide();
			$('#divLienAction').hide();
        }
		else if (selectedRadio == 'DebtorName') {
			$("#rdbIndividual").prop("checked", true);
            settings.UI.$DebtorSecuredpartyRow.show();
            settings.UI.$FirstName.focus();
			settings.UI.$IndividualRadio.show();
			$('.trIndividual').show();
			$("#lblIndividual").show();

			// Hide all trOrganization rows
			$(".trOrganization").hide();

			$('#divLienActionType').hide();
			$('#divLienAction').hide();
			$('#ddlFilingType').empty().append('<option value="">-- Select --</option>');
        }
        else if (selectedRadio == 'SecuredParty') {
            settings.UI.$DebtorSecuredpartyRow.show();
            settings.UI.$FirstName.focus();
            settings.UI.$IndividualRadio.hide();
            $("#lblIndividual").hide();
            settings.UI.$OrganizationRadio.prop('checked', true).trigger('click');
		}
		else if (selectedRadio == 'LienNo') {
			settings.UI.$LienNoRow.show();
			settings.UI.$LienNo.focus();
		}
	}
	/// UCC Search button click event
	self.SearchButtonClick = function () {
		if (enableRequiredFields) {
			if (settings.UI.$FilingNoRadio[0].checked) {
				if (settings.UI.$FilingNo.val() == "") {
					errorDialog('Filing Number is required for searching.');
					return false;
				}
			}
			if (showLienNumberRadioButton) {
				if (settings.UI.$LienNoRadio[0].checked) {
					if (settings.UI.$LienNo.val() == "") {
						errorDialog('Lien Number is required for searching.');
						return false;
					}
				}
			}

			if (settings.UI.$DebtorNameRadio[0].checked) {
				if (settings.UI.$OrganizationRadio[0].checked) {
					if (settings.UI.$OrgName.val() == "") {
						errorDialog('Organization Name is required for searching.');
						return false;
					}
					if (settings.UI.$OrgName.val().length < 3) {
						errorDialog('Organization Name must contain at least three characters.');
						return false;
					}
				}
				if (settings.UI.$IndividualRadio[0].checked) {
					if (settings.UI.$LastName.val() == "") {
						errorDialog('Individual Surname is required for searching.');
						return false;
					}
					if (settings.UI.$LastName.val().length < 2) {
						errorDialog('Individual Surname must contain at least two characters.');
						return false;
					}
				}
			}
		}

		var filingDateFlag = self.CompareTwoDates(settings.UI.$FilingDateFrom.val(), settings.UI.$FilingDateTo.val());
		if (!filingDateFlag)
			return false;
		var lapseDateFlag = self.CompareTwoDates(settings.UI.$LapseDateFrom.val(), settings.UI.$LapseDateTo.val());
		if (!lapseDateFlag)
			return false;
		$('#hdnSuffixDesc').val($('#ddlSuffix option:selected').text());
		var x = document.getElementsByTagName("form");
		x[0].submit();
	};
	//// Remove the input controls
	self.ClearInputFields = function () {
		settings.UI.$MainTable.find("input[type=text],select").val("");

		settings.UI.$IndividualRadio.prop('checked', true).trigger('click');
		settings.UI.$LienNoRadio.prop('checked', true).trigger('click');
		settings.UI.$LienAction.hide();
		settings.UI.$LienActionType.hide();	
	};

	settings.UI.$UCCSearchTable.keypress(function (e) {
		var ele = e.target || e.srcElement;
		if (e.which == 13) {
			if ($("#errorDialog").dialog("isOpen") == true) {
				return true;
			}
			else {
				self.SearchButtonClick();
				return false;
			}
		}
	});

	// pagination of result search grid
	uccGrid.init({
		url: settings.URLs.UCCSearchResults,
		sortBy: '',
		sortType: "a",
		nodeNum: -1,
		pageIdx: 1,
		local: false,
		headerRowId: "ListRow_xhtml_grid",
		updateTargetId: "tdUCCList"
	});
	
	self.CompareTwoDates = function (txtStartDate, txtEndDate) {
		var startDate = new Date(txtStartDate);
		var endDate = new Date(txtEndDate);
		var todaysDate = new Date();

		if (startDate.toString() != 'Invalid Date' && endDate.toString() != 'Invalid Date') {
			if (new Date(startDate) <= new Date(endDate)) {
				return true;
			}
			else {
				errorDialog("Start Date cannot be greater than End Date.");
				return false;
			}
		}
		else
			return true;
	}
};