<#
.Synopsis
    Functions and variables for word app
#>
$pdf_format = 17
function open-word
{
    # Returns a new word app object
    return New-Object -ComObject Word.Application
}

function close-word
{
    # Closes a word app object
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)] $word_app
    )
	Begin
	{
		$word_app.Quit()

		#Release Word objects
		[System.Runtime.Interopservices.Marshal]::ReleaseComObject($word_app) | Out-Null
	}
}

function doc2pdf
{
    #Saves a word document as pdf file
	Param
	(
		[Parameter(Mandatory=$true,  Position=0)] [string] $doc_file, # word document
		[Parameter(Mandatory=$true,  Position=1)] [string] $pdf_file, # pdf file
		[Parameter(Mandatory=$true,  Position=2)] $word_app           # word app object
	)
	Begin
	{
		$document = $word_app.Documents.Open($doc_file)

        #Checking for tracked files
        if($document.Revisions.Count -ge 1){
            Write-Host("W A R N I N G ! $($document.Revisions.Count) tracked changes in file: accepting them")
			$document.Revisions.AcceptAll()
		}

        #Checking for comments
        if($document.Comments.Count -ge 1){
		    Write-Host("W A R N I N G ! $($document.Comments.Count) comments in file: accepting them")
            foreach($comment in $document.comments){
			    $comment.Delete()
			}
		}

        #Disabling Track changes so the SaveAs is executed without dialogues
		$document.TrackRevisions = $false
		$document.ShowRevisions = $false

		# Save this File as a PDF in Word 2010/2013
		$document.SaveAs([ref] $pdf_file, [ref] $pdf_format)
		$document.Close()
	}
}

#Export-ModuleMember -Function *