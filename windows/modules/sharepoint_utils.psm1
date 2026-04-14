<#
.Synopsis
    Functions to be used for Sharepoint operations
#>

function Load-Execute
{
    Param
    (
        [Microsoft.SharePoint.Client.ClientContext] $context,
        [Microsoft.SharePoint.Client.ClientObject] $objectToLoad
    )
    $context.Load($objectToLoad)
    $context.ExecuteQuery()
}

function Get_File_attributes
{
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)][Microsoft.SharePoint.Client.ClientContext] $context,
        [Parameter(Mandatory=$true,  Position=1)][Microsoft.SharePoint.Client.File] $file_element
    )
	Begin
	{
	    $majorv = $file_element.MajorVersion
		$minorv = $file_element.MinorVersion
		$status = $file_element.Level
		$fileName = $file_element.Name
		try
		{
			$path = $file_element.ServerRelativeUrl
		}
		catch {
			$path = """"
		}
		$author = $file_element.Author
		$editor = $file_element.ModifiedBy
		$comment = $file_element.CheckInComment
		Load-Execute $context $author
		$author_id = $author.Id
		$author_email = $author.Email
		Load-Execute $context $editor
		$editor_email = $editor.Email
		$versions = $file_element.versions
		Load-Execute $context $versions
		Write-Host "$path,$majorv.$minorv,$status,$author_id,$author_email,$editor_email,$comment"
		$data = @{
			Filename = $path
			Version = "$majorv.$minorv"
			Status = $status
			Author_Id = $author_id
			Author_Email = $author_email
			Editor_Email = $editor_email
			Comment = $comment
		}
		$row = New-Object PSObject -Property $data
		return $row
	}
}

function Query_Files
{
    [CmdletBinding()]
    [OutputType([int])]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)][Microsoft.SharePoint.Client.ClientContext] $context,
        [Parameter(Mandatory=$true,  Position=1)][Microsoft.SharePoint.Client.FileCollection] $Files
    )

    Begin
    {
		Load-Execute $context $Files
		foreach ($file_element in $Files)
		{
			$file_name = $file_element.Name
			$file_name_low = $file_name.ToLower()
			$file_name_l = $file_name_low.Split(".")
			$file_ext = $file_name_l[$file_name_l.length - 1]
			$file_name_without_ext = $file_name_l[0]
			$ValidFile = $FALSE
			if ($global:AcceptFiles -contains $file_ext)
			{
				$ValidFile = $TRUE
				foreach($ignored in $global:IgnoredFiles)
				{
					if (($file_name_without_ext -match $ignored) -or ($file_name_without_ext.Length -gt 64))
					{
					    Write-Host "Ignoring non-configuration item ""$file_name"" per ""$ignored"" or length"
						$ValidFile = $FALSE

						$global:non_configuration_items += $file_name
						break
					}
				}
				if ($ValidFile -eq $TRUE) #Not ignored file
				{
					if ($global:ExternalFiles -match $file_name)
					{
						Write-Host "Ignoring external file ""$file_name"""
						$ValidFile = $FALSE

						$global:ext_files += $file_name
					}
				}
			}
			else {
			    Write-Host "$file_name has an invalid extension: ""$file_ext"""
			}
			if ($ValidFile -eq $TRUE)
			{
				$row = Get_File_attributes $context $file_element
				$global:csv_contents += $row
				$reason = @()
				if ($file_name -match " "){
					Write-Host "Bad white space in ""$file_name"""
					$reason += "Bad white space"
					$ValidFile = $FALSE
				}

				$prefix_found = $FALSE
				foreach($prefix in $global:ProjectPrefixes){
					$prefix = ("{0}_" -f $prefix.ToLower())
					if ($file_name_low.StartsWith($prefix.ToLower())){
						$prefix_found = $TRUE
					}
				}
				if (-Not $prefix_found){
					Write-Host "Bad prefix ""$prefix"" in ""$file_name"""
					$reason += "Bad prefix"
					$ValidFile = $FALSE
				}

				$file_comment = $row.Comment
				if ([string]::IsNullOrWhiteSpace($file_comment)){
					Write-Host "Last version of ""$file_name"" without comment or blank"
					$reason += "Last version without comments"
					$ValidFile = $FALSE
				}

				$file_path = $row.Filename
				$ci_found = $FALSE
				if ($global:ci_files -contains $file_path){
					$ci_found = $TRUE #File is in Configuration Item List
				}
				else{
					foreach ($cidir in $global:ci_dirs){
						if ($ci_dir -match $file_path){
							$ci_found = $TRUE #File is under a Configuration item Directory
						}
					}
				}
				if ($ci_found -eq $FALSE){
					$ValidFile = $FALSE
					$reason += "File not in Configuration Item list item nor Directory"
				}

				if (-Not $ValidFile){
					$row.Comment = $reason -join ","
					$global:csv_wrong_contents += $row
				}
			}
		}
	}
}

function Query_SubFolders
{
    [CmdletBinding()]
    [OutputType([int])]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)][Microsoft.SharePoint.Client.ClientContext] $context,
        [Parameter(Mandatory=$true,  Position=1)][Microsoft.SharePoint.Client.FolderCollection] $Folders
    )

    Begin
    {
		$AllDirs = @()
		Load-Execute $context $Folders

		foreach($dir in $Folders)
		{
			$dirname = ($dir.Name).ToLower()
			$ValidDir = $TRUE
			foreach($ignored in $global:IgnoreFolders)
			{
				if ($dirname -match $ignored.ToLower())
				{
					$ValidDir = $FALSE
					$mypath = $dir.ServerRelativeUrl
					Write-Host "Ignoring $mypath as ""$ignored"" included in dir_ignore"
					break
				}

			}
			if ($ValidDir -eq $TRUE)
			{
				$AllDirs += $dir
				$AllDirs += Query_SubFolders $context $dir.Folders
			}
		}
		return $AllDirs
	}
}

function Query_Folders
{
    [CmdletBinding()]
    [OutputType([int])]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)][Microsoft.SharePoint.Client.ClientContext] $context,
        [Parameter(Mandatory=$true,  Position=1)][Microsoft.SharePoint.Client.FolderCollection] $Folders,
		[Parameter(Mandatory=$false,  Position=2)][String] $Directory
    )

    Begin
    {
		$AllDirs = @()
		Load-Execute $context $Folders

		foreach($dir in $Folders)
		{
			$dirname = ($dir.Name).ToLower()
			Write-Host "Processing root directory ""$dirname""..."
			$ValidDir = $TRUE
			if($dir.Name -eq $Directory -Or $Directory -eq "")
			{
				foreach($ignored in $global:IgnoreFolders.ToLower())
				{
					if ($dirname -match $ignored)
					{
						$mypath = $dir.ServerRelativeUrl
					    Write-Host "Ignoring $mypath as ""$ignored"" included in Directories to ignore"
						$ValidDir = $FALSE
						break
					}
				}
			}
			else {
				$ValidDir = $FALSE
				Write-Host "Ignoring $dirname Root Directory"
			}
			if ($ValidDir -eq $TRUE)
			{
				$AllDirs += $dir
				Write-Host "Checking subdirectories for $dirname :"
				$AllDirs += Query_SubFolders $context $dir.Folders
			}
		}
		return $AllDirs
	}
}
